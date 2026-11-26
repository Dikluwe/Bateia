/**
 * Crystalline Lineage
 * @prompt 00_nucleo/prompts/01_core/usecase/insight_directed_context.md
 * @layer L1
 * @updated 2026-11-16
 */
package usecase

import (
	d "bateia/01_core/domain"
	gp "bateia/01_core/parser"
	"context"
	"encoding/json"
	"errors"
	"reflect"
	"sort"
	"strings"
	"unicode"
)

type dcFile struct {
	source d.DCFile
	lines  []string
}
type dcParsed struct {
	index gp.GoContextIndex
	err   error
}
type dcEngine struct {
	ctx        context.Context
	files      map[string]dcFile
	cache      map[string]dcParsed
	budget     d.DCBudget
	costs      d.DCCosts
	sourceID   string
	workReason string
}
type dcLedger struct {
	scopes   []d.DCScope
	excerpts []d.DCExcerpt
}

func DeepenInsightContext(ctx context.Context, r d.InsightDirectedContextRequest) (d.InsightDirectedContextReport, error) {
	empty := d.InsightDirectedContextReport{}
	if ctx == nil {
		return empty, d.ErrInvalidRunInput
	}
	if e := ctx.Err(); e != nil {
		return empty, e
	}
	if e := d.ValidateDirectedValue(r); e != nil {
		return empty, e
	}
	if e := dcIntent(r.Intent); e != nil {
		return empty, e
	}
	if e := dcOperation(r.Operation, r.Targets); e != nil {
		return empty, e
	}
	if (r.Operation == "start" && r.Previous != nil) || (r.Operation != "start" && (r.Previous == nil || r.Seed != nil)) {
		return empty, d.ErrInvalidRunInput
	}
	// Check aggregate original payload before copying/encoding any DTO.
	if r.Seed != nil {
		n := 0
		for _, x := range r.Seed.Excerpts {
			n += len(x.Text)
		}
		if n > r.SessionLimits.TotalBytes || len(r.Seed.Excerpts) > r.SessionLimits.TotalExcerpts || len(r.Seed.Scopes) > r.SessionLimits.TotalScopes {
			return empty, d.ErrInvalidRunInput
		}
	}
	if r.Previous != nil {
		n, count, scopes := 0, 0, 0
		if seed := r.Previous.Header.Seed; seed != nil {
			scopes += len(seed.Scopes)
			for _, x := range seed.Excerpts {
				n += len(x.Text)
				count++
			}
		}
		for _, round := range r.Previous.Rounds {
			scopes += len(round.ScopesAdded)
			for _, x := range round.ExcerptsAdded {
				n += len(x.Text)
				count++
			}
		}
		if n > 65536 || count > 128 || scopes > 32 {
			return empty, d.ErrIntegrity
		}
		encoded, err := d.DirectedCanonical(*r.Previous)
		if err != nil || len(encoded) > d.DirectedMaxContextBytes {
			return empty, d.ErrIntegrity
		}
	}
	// Own every returned slice and pointer; no aliases survive the API boundary.
	raw, e := json.Marshal(r)
	if e != nil {
		return empty, d.ErrInvalidRunInput
	}
	var owned d.InsightDirectedContextRequest
	if e = json.Unmarshal(raw, &owned); e != nil {
		return empty, e
	}
	r = owned
	engine := dcEngine{ctx: ctx, files: map[string]dcFile{}, cache: map[string]dcParsed{}, budget: r.Budget}
	repo := r.Source.Repository
	for _, s := range []string{repo.Owner, repo.Repo} {
		if strings.ContainsAny(s, "/\\") || strings.IndexFunc(s, func(c rune) bool { return unicode.IsSpace(c) || unicode.IsControl(c) }) >= 0 {
			return empty, d.ErrInvalidRunInput
		}
	}
	manifest := []d.DCManifestItem{}
	for _, f := range r.Source.Files {
		if !dcPath(f.Path) || engine.files[f.Path].source.Path != "" {
			return empty, d.ErrInvalidRunInput
		}
		for _, c := range f.Content {
			if unicode.IsControl(c) && c != '\t' && c != '\r' && c != '\n' {
				return empty, d.ErrInvalidRunInput
			}
		}
		if d.DirectedContentHash(f.Content) != f.ContentSHA256 {
			return empty, d.ErrIntegrity
		}
		engine.costs.SourceBytesValidated += len(f.Content)
		if engine.costs.SourceBytesValidated > 1<<20 {
			return empty, d.ErrInvalidRunInput
		}
		lines := []string{}
		if f.Content != "" {
			lines = strings.SplitAfter(f.Content, "\n")
			if lines[len(lines)-1] == "" {
				lines = lines[:len(lines)-1]
			}
		}
		engine.files[f.Path] = dcFile{f, lines}
		manifest = append(manifest, d.DCManifestItem{Path: f.Path, ContentSHA256: f.ContentSHA256, SizeBytes: len(f.Content)})
	}
	sort.Slice(manifest, func(i, j int) bool { return manifest[i].Path < manifest[j].Path })
	sourceHash, e := d.DirectedHash(map[string]any{"repository": repo, "source_manifest": manifest})
	if e != nil {
		return empty, e
	}
	engine.sourceID = "dsource_" + sourceHash
	header := d.DCHeader{PolicyID: r.PolicyID, Repository: repo, SourceManifest: manifest, SourceID: engine.sourceID, RootQuestion: r.Intent.Question, SessionLimits: r.SessionLimits}
	ledger := dcLedger{scopes: []d.DCScope{}, excerpts: []d.DCExcerpt{}}
	current := d.DCContext{SchemaVersion: d.DirectedContextVersion, Header: header, Rounds: []d.DCRound{}}
	if r.Previous != nil {
		prev := *r.Previous
		header.Seed = prev.Header.Seed
		if !reflect.DeepEqual(header, prev.Header) {
			return empty, d.ErrIntegrity
		}
		current.Header = header
		if e = engine.validatePrevious(prev, &ledger); e != nil {
			return empty, e
		}
		current = prev
	} else if r.Seed != nil {
		seed := &d.DCSeed{Origin: r.Seed.Origin, Scopes: []d.DCScope{}, Excerpts: []d.DCExcerpt{}}
		if strings.TrimSpace(seed.Origin.Label) == "" || strings.TrimSpace(seed.Origin.Reference) == "" {
			return empty, d.ErrInvalidRunInput
		}
		for _, s := range r.Seed.Scopes {
			f, ok := engine.files[s.Path]
			if !ok || !dcRangeOK(s.StartLine, s.EndLine, len(f.lines)) {
				return empty, d.ErrInvalidRunInput
			}
			scope := d.DCScope{Kind: "RANGE", Path: s.Path, ContentSHA256: f.source.ContentSHA256, StartLine: s.StartLine, EndLine: s.EndLine, Method: "SUPPLIED_RANGE"}
			scope.ID, e = d.DirectedScopeID(engine.sourceID, scope)
			if e != nil {
				return empty, e
			}
			seed.Scopes = append(seed.Scopes, scope)
		}
		for _, x := range r.Seed.Excerpts {
			ex := d.DCExcerpt{Path: x.Path, ContentSHA256: x.ContentSHA256, StartLine: x.StartLine, EndLine: x.EndLine, Text: x.Text, OriginID: x.OriginID}
			ex.ID, e = d.DirectedExcerptID(engine.sourceID, ex)
			if e != nil {
				return empty, e
			}
			seed.Excerpts = append(seed.Excerpts, ex)
		}
		current.Header.Seed = seed
		header = current.Header
		if e = engine.admitSeed(seed, &ledger, r.SessionLimits); e != nil {
			return empty, e
		}
	}
	var parent *string
	if r.Previous != nil {
		v := current.ID
		parent = &v
	}
	reqHash, e := d.DirectedRequestHash(header, parent, r.Operation, r.Intent, r.Targets, r.Budget)
	if e != nil {
		return empty, e
	}
	if len(current.Rounds) >= r.SessionLimits.Rounds {
		return engine.unchanged(current, ledger, reqHash, parent, "SESSION_ROUND_LIMIT")
	}
	round := d.DCRound{Index: len(current.Rounds) + 1, ParentContextID: parent, RequestSHA256: reqHash, Operation: r.Operation, Intent: r.Intent, Targets: r.Targets, Budget: r.Budget, ScopesAdded: []d.DCScope{}, ExcerptsAdded: []d.DCExcerpt{}, TargetResults: []d.DCTargetResult{}, ExecutionState: "COMPLETED", StopReason: "TARGETS_PROCESSED"}
	oldLedger := dcLedger{scopes: append([]d.DCScope{}, ledger.scopes...), excerpts: append([]d.DCExcerpt{}, ledger.excerpts...)}
	initial := dcUsage(ledger)
	global := ""
	first := ""
	allCovered := true
	// Anchors and read scopes resolve only against retained context, not this round's additions.
	for i, t := range r.Targets {
		result := d.DCTargetResult{TargetIndex: i, ExcerptIDs: []string{}, Candidates: []d.DCUnitHint{}, Reason: "TARGETS_PROCESSED"}
		if global != "" {
			result.Status = "NOT_ATTEMPTED"
			result.Reason = global
			round.TargetResults = append(round.TargetResults, result)
			continue
		}
		scope, area, status, reason, hints, truncated, err := engine.resolve(t, r.Operation, oldLedger)
		if err != nil {
			return empty, err
		}
		result.Candidates = hints
		result.CandidatesTruncated = truncated
		if status != "" {
			result.Status = status
			result.Reason = reason
			allCovered = false
			if status == "WORK_LIMIT" {
				global = reason
			}
			if first == "" {
				first = reason
			}
			round.TargetResults = append(round.TargetResults, result)
			continue
		}
		if !dcHasScope(ledger.scopes, scope.ID) {
			if len(ledger.scopes) >= r.SessionLimits.TotalScopes {
				result.Status = "NOT_ATTEMPTED"
				result.Reason = "SESSION_SCOPE_LIMIT"
				global = result.Reason
				allCovered = false
				round.TargetResults = append(round.TargetResults, result)
				continue
			}
			ledger.scopes = append(ledger.scopes, scope)
			round.ScopesAdded = append(round.ScopesAdded, scope)
		}
		sid := scope.ID
		result.ScopeID = &sid
		gaps := dcMissing(area, scope.Path, ledger.excerpts)
		if t.Kind == "relative" && t.Side == "before" {
			for a, b := 0, len(gaps)-1; a < b; a, b = a+1, b-1 {
				gaps[a], gaps[b] = gaps[b], gaps[a]
			}
		}
		result.Status = "COMPLETE"
		if len(gaps) == 0 {
			result.Status = "ALREADY_COVERED"
		}
		for _, gap := range gaps {
			if err := ctx.Err(); err != nil {
				return empty, err
			}
			text := engine.text(scope.Path, gap.StartLine, gap.EndLine)
			usage := dcUsage(ledger)
			why := ""
			switch {
			case usage.TotalExcerptBytes+len(text) > r.SessionLimits.TotalBytes:
				why = "SESSION_BYTE_LIMIT"
			case usage.TotalExcerpts+1 > r.SessionLimits.TotalExcerpts:
				why = "SESSION_EXCERPT_LIMIT"
			case usage.TotalExcerptBytes-initial.TotalExcerptBytes+len(text) > r.Budget.AdditionalBytes:
				why = "ADDITIONAL_BYTE_LIMIT"
			case usage.TotalExcerpts-initial.TotalExcerpts+1 > r.Budget.NewExcerpts:
				why = "ADDITIONAL_EXCERPT_LIMIT"
			}
			if why != "" {
				result.Status = "PARTIAL"
				if result.Reason == "TARGETS_PROCESSED" {
					result.Reason = why
				}
				if strings.HasPrefix(why, "SESSION_") {
					global = why
					break
				}
				continue
			}
			ex := d.DCExcerpt{Path: scope.Path, ContentSHA256: scope.ContentSHA256, StartLine: gap.StartLine, EndLine: gap.EndLine, Text: text}
			ex.ID, e = d.DirectedExcerptID(engine.sourceID, ex)
			if e != nil {
				return empty, e
			}
			ledger.excerpts = append(ledger.excerpts, ex)
			round.ExcerptsAdded = append(round.ExcerptsAdded, ex)
		}
		for _, ex := range ledger.excerpts {
			if ex.Path == scope.Path && ex.StartLine <= area.EndLine && ex.EndLine >= area.StartLine {
				result.ExcerptIDs = append(result.ExcerptIDs, ex.ID)
			}
		}
		if result.Status != "ALREADY_COVERED" {
			allCovered = false
		}
		if result.Status == "PARTIAL" && first == "" {
			first = result.Reason
		}
		round.TargetResults = append(round.TargetResults, result)
	}
	if e = ctx.Err(); e != nil {
		return empty, e
	}
	round.Usage = dcUsage(ledger)
	round.Usage.NewExcerptBytes = round.Usage.TotalExcerptBytes - initial.TotalExcerptBytes
	round.Usage.NewExcerpts = len(round.ExcerptsAdded)
	round.Usage.NewScopes = len(round.ScopesAdded)
	switch {
	case global != "":
		round.ExecutionState = "LIMIT_REACHED"
		round.StopReason = global
	case allCovered && round.Usage.NewScopes == 0 && round.Usage.NewExcerpts == 0:
		round.ExecutionState = "NO_NEW_CONTEXT"
		round.StopReason = "NO_NEW_CONTENT"
	case first != "":
		round.ExecutionState = "PARTIAL"
		round.StopReason = first
	}
	current.Rounds = append(current.Rounds, round)
	current.ID, e = d.DirectedContextID(current)
	if e != nil {
		return empty, e
	}
	encoded, e := d.DirectedCanonical(current)
	if e != nil {
		return empty, e
	}
	if len(encoded) > d.DirectedMaxContextBytes {
		if r.Previous == nil {
			return empty, d.ErrDirectedContextOutputLimit
		}
		return engine.unchanged(*r.Previous, oldLedger, reqHash, parent, "CONTEXT_SIZE_LIMIT")
	}
	report := engine.report(current, ledger, reqHash, parent)
	idx := round.Index
	report.RoundIndex = &idx
	report.ExecutionState = round.ExecutionState
	report.StopReason = round.StopReason
	report.TargetResults = round.TargetResults
	report.Costs = engine.costsWith(round.Usage)
	if _, e = d.DirectedJSONReport(report); e != nil {
		return empty, e
	}
	if err := ctx.Err(); err != nil {
		return empty, err
	}
	return report, nil
}
func dcIntent(i d.DCIntent) error {
	for _, s := range []string{i.Question, i.FocusQuestion, i.Gap, i.CompletionCondition} {
		if strings.TrimSpace(s) == "" {
			return d.ErrInvalidRunInput
		}
	}
	return nil
}
func dcPath(p string) bool {
	if p == "" || strings.HasPrefix(p, "/") || strings.Contains(p, "\\") || strings.IndexFunc(p, unicode.IsControl) >= 0 {
		return false
	}
	for _, part := range strings.Split(p, "/") {
		if part == "" || part == "." || part == ".." {
			return false
		}
	}
	return true
}
func dcOperation(op string, ts []d.DCTarget) error {
	for _, t := range ts {
		if (op == "read" && (t.Kind != "scope" && t.Kind != "relative" && t.Kind != "range")) || (op != "read" && (t.Kind == "scope" || t.Kind == "relative")) {
			return d.ErrInvalidRunInput
		}
		if t.Path != "" && !dcPath(t.Path) {
			return d.ErrInvalidRunInput
		}
	}
	return nil
}
func dcRangeOK(a, b, n int) bool                   { return a >= 1 && b >= a && b <= n }
func (e *dcEngine) text(p string, a, b int) string { return strings.Join(e.files[p].lines[a-1:b], "") }
func dcHasScope(ss []d.DCScope, id string) bool {
	for _, s := range ss {
		if s.ID == id {
			return true
		}
	}
	return false
}
func dcUsage(l dcLedger) d.DCUsage {
	u := d.DCUsage{TotalScopes: len(l.scopes), TotalExcerpts: len(l.excerpts)}
	for _, x := range l.excerpts {
		u.TotalExcerptBytes += len(x.Text)
	}
	return u
}
func dcMissing(area d.DCRange, path string, xs []d.DCExcerpt) []d.DCRange {
	ranges := []d.DCRange{}
	for _, x := range xs {
		if x.Path == path && x.EndLine >= area.StartLine && x.StartLine <= area.EndLine {
			ranges = append(ranges, d.DCRange{StartLine: x.StartLine, EndLine: x.EndLine})
		}
	}
	sort.Slice(ranges, func(i, j int) bool { return ranges[i].StartLine < ranges[j].StartLine })
	out := []d.DCRange{}
	next := area.StartLine
	for _, r := range ranges {
		if next < r.StartLine {
			out = append(out, d.DCRange{StartLine: next, EndLine: r.StartLine - 1})
		}
		if r.EndLine >= next {
			next = r.EndLine + 1
		}
	}
	if next <= area.EndLine {
		out = append(out, d.DCRange{StartLine: next, EndLine: area.EndLine})
	}
	return out
}
func (e *dcEngine) parse(path string) (gp.GoContextIndex, error) {
	if p, ok := e.cache[path]; ok {
		return p.index, p.err
	}
	f := e.files[path].source
	if len(f.Content) == 0 {
		index := gp.GoContextIndex{}
		e.cache[path] = dcParsed{index, gp.ErrGoContextParse}
		return index, gp.ErrGoContextParse
	}
	remaining := e.budget.ParseBytes - e.costs.ParseBytes
	if len(f.Content) > remaining {
		e.workReason = "PARSE_BYTE_LIMIT"
		return gp.GoContextIndex{}, d.ErrDirectedContextWorkLimit
	}
	nodes := e.budget.ASTNodes - e.costs.ASTNodes
	if nodes < 1 {
		e.workReason = "AST_NODE_LIMIT"
		return gp.GoContextIndex{}, d.ErrDirectedContextWorkLimit
	}
	index, err := gp.LocateGoContext(e.ctx, path, f.Content, gp.GoContextLimits{ParseBytes: remaining, ASTNodes: nodes})
	e.costs.ParseBytes += index.ParseBytes
	e.costs.ASTNodes += index.ASTNodes
	if errors.Is(err, d.ErrDirectedContextWorkLimit) {
		e.workReason = "AST_NODE_LIMIT"
	}
	e.cache[path] = dcParsed{index, err}
	return index, err
}
func (e *dcEngine) resolve(t d.DCTarget, op string, l dcLedger) (d.DCScope, d.DCRange, string, string, []d.DCUnitHint, bool, error) {
	scope := d.DCScope{}
	area := d.DCRange{}
	hints := []d.DCUnitHint{}
	truncated := false
	status := ""
	reason := "TARGET_UNAVAILABLE"
	if err := e.ctx.Err(); err != nil {
		return scope, area, "", "", hints, false, err
	}
	if t.Kind == "scope" || t.Kind == "relative" || op == "read" {
		found := false
		for _, s := range l.scopes {
			if ((t.Kind == "scope" || t.Kind == "relative") && s.ID == t.ScopeID) || (t.Kind == "range" && s.Path == t.Path && t.StartLine >= s.StartLine && t.EndLine <= s.EndLine) {
				scope = s
				found = true
				break
			}
		}
		if !found {
			return scope, area, "SCOPE_EXTENSION_REQUIRED", reason, hints, false, nil
		}
		area = d.DCRange{StartLine: scope.StartLine, EndLine: scope.EndLine}
		if t.Kind == "range" {
			area = d.DCRange{StartLine: t.StartLine, EndLine: t.EndLine}
		}
		if t.Kind == "relative" {
			var anchor *d.DCExcerpt
			for i := range l.excerpts {
				x := &l.excerpts[i]
				if x.ID == t.AnchorExcerptID && x.Path == scope.Path && x.EndLine >= scope.StartLine && x.StartLine <= scope.EndLine {
					anchor = x
					break
				}
			}
			if anchor == nil {
				return scope, area, "NOT_FOUND", reason, hints, false, nil
			}
			matches := []int{}
			lines := e.files[scope.Path].lines
			for line := max(anchor.StartLine, scope.StartLine); line <= min(anchor.EndLine, scope.EndLine); line++ {
				v := strings.Trim(lines[line-1], " \t\r\n")
				if v == strings.Trim(t.AnchorText, " \t\r\n") && (t.AnchorLine == nil || *t.AnchorLine == line) {
					matches = append(matches, line)
				}
			}
			if len(matches) == 0 {
				return scope, area, "NOT_FOUND", reason, hints, false, nil
			}
			if len(matches) > 1 {
				for _, line := range matches {
					if len(hints) == 8 {
						truncated = true
						break
					}
					hints = append(hints, d.DCUnitHint{Path: scope.Path, StartLine: line, EndLine: line, Method: "RETAINED_ANCHOR"})
				}
				return scope, area, "AMBIGUOUS", reason, hints, truncated, nil
			}
			if t.Side == "before" {
				area.EndLine = matches[0] - 1
			} else {
				area.StartLine = matches[0] + 1
			}
		}
		return scope, area, "", "", hints, false, nil
	}
	f, ok := e.files[t.Path]
	if !ok {
		return scope, area, "SOURCE_NOT_PROVIDED", reason, hints, false, nil
	}
	scope = d.DCScope{Path: t.Path, ContentSHA256: f.source.ContentSHA256, StartLine: 1, EndLine: len(f.lines)}
	switch t.Kind {
	case "file":
		scope.Kind = "FILE"
		scope.Method = "FILE_LINES"
		if len(f.lines) == 0 {
			status = "EMPTY_FILE"
		}
	case "range":
		scope.Kind = "RANGE"
		scope.Method = "EXPLICIT_RANGE"
		scope.StartLine = t.StartLine
		scope.EndLine = t.EndLine
		if !dcRangeOK(t.StartLine, t.EndLine, len(f.lines)) {
			status = "NOT_FOUND"
		}
	case "symbol":
		if !strings.HasSuffix(t.Path, ".go") {
			status = "UNSUPPORTED_LANGUAGE"
			break
		}
		index, err := e.parse(t.Path)
		if err != nil {
			switch {
			case errors.Is(err, d.ErrDirectedContextWorkLimit):
				status = "WORK_LIMIT"
				reason = e.workReason
			case errors.Is(err, gp.ErrGoContextParse):
				status = "PARSE_ERROR"
			default:
				return scope, area, "", "", hints, false, err
			}
			break
		}
		units := []gp.GoContextUnit{}
		for _, u := range index.Units {
			if u.Name == t.Name && (t.Receiver == nil || (u.Receiver != nil && *t.Receiver == *u.Receiver)) {
				units = append(units, u)
			}
		}
		if len(units) == 0 {
			status = "NOT_FOUND"
		} else if len(units) > 1 {
			status = "AMBIGUOUS"
			for _, u := range units {
				if len(hints) == 8 {
					truncated = true
					break
				}
				name := u.Name
				hints = append(hints, d.DCUnitHint{Path: t.Path, StartLine: u.StartLine, EndLine: u.EndLine, Name: &name, Receiver: u.Receiver, Method: "GO_AST"})
			}
		} else {
			u := units[0]
			name := u.Name
			scope.Kind = "SYMBOL"
			scope.Method = "GO_AST"
			scope.Name = &name
			scope.Receiver = u.Receiver
			scope.StartLine = u.StartLine
			scope.EndLine = u.EndLine
		}
	}
	if status != "" {
		return scope, area, status, reason, hints, truncated, nil
	}
	var err error
	scope.ID, err = d.DirectedScopeID(e.sourceID, scope)
	area = d.DCRange{StartLine: scope.StartLine, EndLine: scope.EndLine}
	return scope, area, "", "", hints, false, err
}

func (e *dcEngine) admitSeed(seed *d.DCSeed, l *dcLedger, limits d.DCSessionLimits) error {
	if seed == nil {
		return nil
	}
	for _, s := range seed.Scopes {
		if s.Kind != "RANGE" || s.Method != "SUPPLIED_RANGE" || s.Name != nil || s.Receiver != nil {
			return d.ErrIntegrity
		}
		if err := e.admitScope(s, l); err != nil {
			return err
		}
	}
	for _, x := range seed.Excerpts {
		if err := e.admitExcerpt(x, l); err != nil {
			return err
		}
	}
	u := dcUsage(*l)
	if u.TotalExcerptBytes > limits.TotalBytes || u.TotalExcerpts > limits.TotalExcerpts || u.TotalScopes > limits.TotalScopes {
		return d.ErrInvalidRunInput
	}
	return nil
}
func (e *dcEngine) admitScope(s d.DCScope, l *dcLedger) error {
	f, ok := e.files[s.Path]
	if !ok || s.ContentSHA256 != f.source.ContentSHA256 || !dcRangeOK(s.StartLine, s.EndLine, len(f.lines)) || dcHasScope(l.scopes, s.ID) {
		return d.ErrIntegrity
	}
	id, err := d.DirectedScopeID(e.sourceID, s)
	if err != nil || id != s.ID {
		return d.ErrIntegrity
	}
	switch s.Kind {
	case "FILE":
		if s.Method != "FILE_LINES" || s.Name != nil || s.Receiver != nil || s.StartLine != 1 || s.EndLine != len(f.lines) {
			return d.ErrIntegrity
		}
	case "RANGE":
		if (s.Method != "SUPPLIED_RANGE" && s.Method != "EXPLICIT_RANGE") || s.Name != nil || s.Receiver != nil {
			return d.ErrIntegrity
		}
	case "SYMBOL":
		if s.Method != "GO_AST" || s.Name == nil {
			return d.ErrIntegrity
		}
		index, err := e.parse(s.Path)
		if err != nil {
			if errors.Is(err, d.ErrDirectedContextWorkLimit) || errors.Is(err, context.Canceled) || errors.Is(err, context.DeadlineExceeded) {
				return err
			}
			return d.ErrIntegrity
		}
		found := false
		for _, u := range index.Units {
			if u.Name == *s.Name && reflect.DeepEqual(u.Receiver, s.Receiver) && u.StartLine == s.StartLine && u.EndLine == s.EndLine {
				found = true
				break
			}
		}
		if !found {
			return d.ErrIntegrity
		}
	default:
		return d.ErrIntegrity
	}
	l.scopes = append(l.scopes, s)
	return nil
}
func (e *dcEngine) admitExcerpt(x d.DCExcerpt, l *dcLedger) error {
	f, ok := e.files[x.Path]
	if !ok || x.ContentSHA256 != f.source.ContentSHA256 || !dcRangeOK(x.StartLine, x.EndLine, len(f.lines)) {
		return d.ErrIntegrity
	}
	id, err := d.DirectedExcerptID(e.sourceID, x)
	if err != nil || id != x.ID || x.Text != e.text(x.Path, x.StartLine, x.EndLine) {
		return d.ErrIntegrity
	}
	contained := false
	for _, s := range l.scopes {
		if s.Path == x.Path && s.StartLine <= x.StartLine && s.EndLine >= x.EndLine {
			contained = true
		}
	}
	if !contained {
		return d.ErrIntegrity
	}
	for _, old := range l.excerpts {
		if old.Path == x.Path && x.StartLine <= old.EndLine && x.EndLine >= old.StartLine {
			return d.ErrIntegrity
		}
	}
	l.excerpts = append(l.excerpts, x)
	return nil
}
func (e *dcEngine) validatePrevious(c d.DCContext, l *dcLedger) error {
	b, err := d.DirectedCanonical(c)
	if err != nil || len(b) > d.DirectedMaxContextBytes {
		return d.ErrIntegrity
	}
	limits := c.Header.SessionLimits
	if len(c.Rounds) > limits.Rounds {
		return d.ErrIntegrity
	}
	if err = e.admitSeed(c.Header.Seed, l, limits); err != nil {
		return err
	}
	var parent *string
	prefix := d.DCContext{SchemaVersion: c.SchemaVersion, Header: c.Header, Rounds: []d.DCRound{}}
	for i, round := range c.Rounds {
		if err = e.ctx.Err(); err != nil {
			return err
		}
		if round.Index != i+1 || !reflect.DeepEqual(parent, round.ParentContextID) || round.Intent.Question != c.Header.RootQuestion || dcIntent(round.Intent) != nil || dcOperation(round.Operation, round.Targets) != nil || (i == 0 && round.Operation != "start") || (i > 0 && round.Operation == "start") {
			return d.ErrIntegrity
		}
		hash, err := d.DirectedRequestHash(c.Header, parent, round.Operation, round.Intent, round.Targets, round.Budget)
		if err != nil || hash != round.RequestSHA256 {
			return d.ErrIntegrity
		}
		before := dcUsage(*l)
		old := dcLedger{scopes: append([]d.DCScope{}, l.scopes...), excerpts: append([]d.DCExcerpt{}, l.excerpts...)}
		authorized := []struct {
			scope d.DCScope
			area  d.DCRange
		}{}
		if len(round.TargetResults) != len(round.Targets) {
			return d.ErrIntegrity
		}
		for targetIndex, t := range round.Targets {
			// Diagnostics without a delivered scope do not require historical parser work.
			if round.TargetResults[targetIndex].ScopeID == nil {
				continue
			}
			// A former WORK_LIMIT is not replayed as proof of historical CPU work.
			scope, area, status, _, _, _, er := e.resolve(t, round.Operation, old)
			if er != nil {
				return er
			}
			if status == "WORK_LIMIT" {
				return d.ErrDirectedContextWorkLimit
			}
			if status == "" {
				authorized = append(authorized, struct {
					scope d.DCScope
					area  d.DCRange
				}{scope, area})
			}
		}
		if round.Operation == "read" && len(round.ScopesAdded) > 0 {
			return d.ErrIntegrity
		}
		for _, s := range round.ScopesAdded {
			permitted := false
			for _, a := range authorized {
				if a.scope.ID == s.ID {
					permitted = true
				}
			}
			if !permitted || s.Method == "SUPPLIED_RANGE" {
				return d.ErrIntegrity
			}
			if err = e.admitScope(s, l); err != nil {
				return err
			}
		}
		for _, x := range round.ExcerptsAdded {
			if x.OriginID != nil {
				return d.ErrIntegrity
			}
			permitted := false
			for _, a := range authorized {
				if x.Path == a.scope.Path && x.StartLine >= a.area.StartLine && x.EndLine <= a.area.EndLine {
					permitted = true
				}
			}
			if !permitted {
				return d.ErrIntegrity
			}
			if err = e.admitExcerpt(x, l); err != nil {
				return err
			}
		}
		usage := dcUsage(*l)
		usage.NewExcerptBytes = usage.TotalExcerptBytes - before.TotalExcerptBytes
		usage.NewExcerpts = usage.TotalExcerpts - before.TotalExcerpts
		usage.NewScopes = usage.TotalScopes - before.TotalScopes
		if usage != round.Usage || usage.TotalExcerptBytes > limits.TotalBytes || usage.TotalExcerpts > limits.TotalExcerpts || usage.TotalScopes > limits.TotalScopes || usage.NewExcerptBytes > round.Budget.AdditionalBytes || usage.NewExcerpts > round.Budget.NewExcerpts || len(round.TargetResults) != len(round.Targets) {
			return d.ErrIntegrity
		}
		for j, result := range round.TargetResults {
			if result.TargetIndex != j {
				return d.ErrIntegrity
			}
			if result.ScopeID != nil {
				var matched *d.DCScope
				for k := range l.scopes {
					if l.scopes[k].ID == *result.ScopeID {
						matched = &l.scopes[k]
					}
				}
				if matched == nil {
					return d.ErrIntegrity
				}
				s, area, status, _, _, _, er := e.resolve(round.Targets[j], round.Operation, old)
				if er != nil {
					return er
				}
				if status != "" || s.ID != *result.ScopeID {
					return d.ErrIntegrity
				}
				if (result.Status == "COMPLETE" || result.Status == "ALREADY_COVERED") && len(dcMissing(area, s.Path, l.excerpts)) != 0 {
					return d.ErrIntegrity
				}
				if result.Status == "ALREADY_COVERED" && len(dcMissing(area, s.Path, old.excerpts)) != 0 {
					return d.ErrIntegrity
				}
			} else if result.Status == "COMPLETE" || result.Status == "ALREADY_COVERED" || result.Status == "PARTIAL" {
				return d.ErrIntegrity
			}
			seen := map[string]bool{}
			for _, id := range result.ExcerptIDs {
				found := false
				for _, x := range l.excerpts {
					if x.ID == id {
						found = true
					}
				}
				if found && result.ScopeID != nil {
					scope, area, status, _, _, _, er := e.resolve(round.Targets[j], round.Operation, old)
					if er != nil {
						return er
					}
					if status != "" {
						return d.ErrIntegrity
					}
					for _, x := range l.excerpts {
						if x.ID == id && (x.Path != scope.Path || x.StartLine > area.EndLine || x.EndLine < area.StartLine) {
							found = false
						}
					}
				}
				if !found || seen[id] || result.ScopeID == nil {
					return d.ErrIntegrity
				}
				seen[id] = true
			}
		}
		state, reason := dcDerivedState(round.TargetResults, usage)
		if round.ExecutionState != state || round.StopReason != reason {
			return d.ErrIntegrity
		}
		prefix.Rounds = append(prefix.Rounds, round)
		id, er := d.DirectedContextID(prefix)
		if er != nil {
			return er
		}
		parent = &id
	}
	if parent == nil || *parent != c.ID {
		return d.ErrIntegrity
	}
	return nil
}
func (e *dcEngine) costsWith(u d.DCUsage) d.DCCosts {
	return d.DCCosts{NewExcerptBytes: u.NewExcerptBytes, TotalExcerptBytes: u.TotalExcerptBytes, NewExcerpts: u.NewExcerpts, TotalExcerpts: u.TotalExcerpts, NewScopes: u.NewScopes, TotalScopes: u.TotalScopes, SourceBytesValidated: e.costs.SourceBytesValidated, ParseBytes: e.costs.ParseBytes, ASTNodes: e.costs.ASTNodes}
}
func (e *dcEngine) report(c d.DCContext, l dcLedger, hash string, parent *string) d.InsightDirectedContextReport {
	coverage := []d.DCCoverage{}
	for _, s := range l.scopes {
		missing := dcMissing(d.DCRange{StartLine: s.StartLine, EndLine: s.EndLine}, s.Path, l.excerpts)
		state := "COMPLETE"
		if len(missing) > 0 {
			state = "PARTIAL"
		}
		coverage = append(coverage, d.DCCoverage{ScopeID: s.ID, State: state, Missing: missing})
	}
	return d.InsightDirectedContextReport{SchemaVersion: d.DirectedReportVersion, RequestSHA256: hash, PreviousContextID: parent, Context: c, ScopeCoverage: coverage, TargetResults: []d.DCTargetResult{}, SemanticState: "NOT_ASSESSED", EffectState: "UNVERIFIED"}
}
func (e *dcEngine) unchanged(c d.DCContext, l dcLedger, hash string, parent *string, reason string) (d.InsightDirectedContextReport, error) {
	if err := e.ctx.Err(); err != nil {
		return d.InsightDirectedContextReport{}, err
	}
	r := e.report(c, l, hash, parent)
	r.ExecutionState = "LIMIT_REACHED"
	r.StopReason = reason
	r.Costs = e.costsWith(dcUsage(l))
	if _, err := d.DirectedJSONReport(r); err != nil {
		return d.InsightDirectedContextReport{}, err
	}
	return r, nil
}

// Derive operational state from bounded per-target diagnostics, never evidence strength.
func dcDerivedState(results []d.DCTargetResult, u d.DCUsage) (string, string) {
	allAlready, allComplete := true, true
	first, global := "", ""
	for _, r := range results {
		allAlready = allAlready && r.Status == "ALREADY_COVERED"
		allComplete = allComplete && (r.Status == "COMPLETE" || r.Status == "ALREADY_COVERED")
		if r.Status != "COMPLETE" && r.Status != "ALREADY_COVERED" {
			if first == "" {
				first = r.Reason
			}
			if strings.HasPrefix(r.Reason, "SESSION_") || r.Status == "WORK_LIMIT" {
				global = r.Reason
			}
		}
	}
	if global != "" {
		return "LIMIT_REACHED", global
	}
	if allAlready && u.NewScopes == 0 && u.NewExcerpts == 0 {
		return "NO_NEW_CONTEXT", "NO_NEW_CONTENT"
	}
	if allComplete {
		return "COMPLETED", "TARGETS_PROCESSED"
	}
	return "PARTIAL", first
}
