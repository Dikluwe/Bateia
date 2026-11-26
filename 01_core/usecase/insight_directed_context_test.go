/**
 * Crystalline Lineage
 * @prompt 00_nucleo/prompts/01_core/usecase/insight_directed_context_test.md
 * @layer L1
 * @updated 2026-11-16
 */
package usecase

import (
	d "bateia/01_core/domain"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"reflect"
	"strings"
	"testing"
)

func dcFixture(path, text string, targets ...d.DCTarget) d.InsightDirectedContextRequest {
	return d.InsightDirectedContextRequest{SchemaVersion: d.DirectedRequestVersion, PolicyID: d.DirectedPolicy, Operation: "start", Intent: d.DCIntent{Question: "What controls admission?", FocusQuestion: "Which branch?", Gap: "The branch is missing.", CompletionCondition: "Deliver the branch."}, Source: d.DCSource{Repository: d.DCRepository{Owner: "example", Repo: "sample", Commit: strings.Repeat("a", 40)}, Files: []d.DCFile{{Path: path, Content: text, ContentSHA256: d.DirectedContentHash(text)}}}, SessionLimits: d.DCSessionLimits{TotalBytes: 32768, TotalExcerpts: 64, TotalScopes: 16, Rounds: 8}, Targets: targets, Budget: d.DCBudget{AdditionalBytes: 8192, NewExcerpts: 8, ParseBytes: 1048576, ASTNodes: 50000}}
}
func dcCall(t *testing.T, r d.InsightDirectedContextRequest) d.InsightDirectedContextReport {
	t.Helper()
	report, e := DeepenInsightContext(context.Background(), r)
	if e != nil {
		t.Fatal(e)
	}
	if report.SemanticState != "NOT_ASSESSED" || report.EffectState != "UNVERIFIED" {
		t.Fatal("promotion")
	}
	return report
}
func dcContinue(r d.InsightDirectedContextRequest, c d.DCContext, op string, targets ...d.DCTarget) d.InsightDirectedContextRequest {
	r.Previous = &c
	r.Seed = nil
	r.Operation = op
	r.Targets = targets
	return r
}
func dcClone(c d.DCContext) d.DCContext {
	b, _ := json.Marshal(c)
	var o d.DCContext
	_ = json.Unmarshal(b, &o)
	return o
}
func TestDirectedContextWholeGapsAndPreservedPrefix(t *testing.T) {
	text := "package p\nfunc F() {\n\tprintln(1)\n}\nfunc G() {}\n"
	r := dcFixture("a.go", text, d.DCTarget{Kind: "symbol", Path: "a.go", Name: "F"})
	r.Budget.AdditionalBytes = 1
	first := dcCall(t, r)
	if first.ExecutionState != "PARTIAL" || len(first.Context.Rounds[0].ScopesAdded) != 1 || len(first.Context.Rounds[0].ExcerptsAdded) != 0 || first.ScopeCoverage[0].State != "PARTIAL" {
		t.Fatalf("oversize unit: %+v", first)
	}
	r.Budget.AdditionalBytes = 8192
	r = dcContinue(r, first.Context, "read", d.DCTarget{Kind: "range", Path: "a.go", StartLine: 3, EndLine: 3})
	second := dcCall(t, r)
	if second.Costs.NewExcerptBytes != len("\tprintln(1)\n") || second.Context.Rounds[1].ExcerptsAdded[0].Text != "\tprintln(1)\n" {
		t.Fatal("range budget")
	}
	r = dcContinue(r, second.Context, "read", d.DCTarget{Kind: "scope", ScopeID: first.Context.Rounds[0].ScopesAdded[0].ID})
	third := dcCall(t, r)
	if third.Costs.NewExcerpts != 2 || third.ScopeCoverage[0].State != "COMPLETE" {
		t.Fatal("remaining gaps", third.Costs)
	}
	if !reflect.DeepEqual(third.Context.Rounds[:2], second.Context.Rounds) {
		t.Fatal("prefix rewritten")
	}
	if first.Context.Rounds[0].Usage.TotalExcerpts != 0 {
		t.Fatal("caller mutated")
	}
	r = dcContinue(r, third.Context, "extend", d.DCTarget{Kind: "symbol", Path: "a.go", Name: "G"}, d.DCTarget{Kind: "symbol", Path: "a.go", Name: "Missing"})
	fourth := dcCall(t, r)
	if fourth.ExecutionState != "PARTIAL" || fourth.Costs.NewExcerpts != 1 || fourth.TargetResults[1].Status != "NOT_FOUND" || fourth.Costs.ParseBytes != len(text) {
		t.Fatal("explicit extension and cache", fourth)
	}
}
func TestDirectedContextSeed14To17(t *testing.T) {
	lines := []string{}
	for i := 1; i <= 17; i++ {
		lines = append(lines, fmt.Sprintf("line %02d\r\n", i))
	}
	text := strings.Join(lines, "")
	r := dcFixture("notes.txt", text, d.DCTarget{Kind: "range", Path: "notes.txt", StartLine: 1, EndLine: 1})
	r.Seed = &d.DCSeedInput{Origin: d.DCOrigin{Label: "Prior readings", Reference: "preserved-pilot"}, Scopes: []d.DCSeedScopeInput{{Path: "notes.txt", StartLine: 1, EndLine: 17}}, Excerpts: []d.DCSeedExcerptInput{}}
	for i := 1; i <= 14; i++ {
		id := fmt.Sprintf("old-%02d", i)
		r.Seed.Excerpts = append(r.Seed.Excerpts, d.DCSeedExcerptInput{Path: "notes.txt", ContentSHA256: d.DirectedContentHash(text), StartLine: i, EndLine: i, Text: lines[i-1], OriginID: &id})
	}
	first := dcCall(t, r)
	if first.Costs.TotalExcerpts != 14 || first.Costs.NewExcerpts != 0 {
		t.Fatal(first.Costs)
	}
	targets := []d.DCTarget{}
	for i := 15; i <= 17; i++ {
		targets = append(targets, d.DCTarget{Kind: "range", Path: "notes.txt", StartLine: i, EndLine: i})
	}
	r = dcContinue(r, first.Context, "read", targets...)
	r.Budget.NewExcerpts = 3
	r.Budget.AdditionalBytes = len(lines[14]) + len(lines[15]) + len(lines[16])
	next := dcCall(t, r)
	if next.Costs.TotalExcerpts != 17 || next.Costs.NewExcerpts != 3 || next.ScopeCoverage[0].State != "COMPLETE" {
		t.Fatal(next.Costs)
	}
	if !reflect.DeepEqual(first.Context.Header.Seed, next.Context.Header.Seed) || !reflect.DeepEqual(first.Context.Rounds, next.Context.Rounds[:1]) {
		t.Fatal("old context lost")
	}
	if *next.Context.Header.Seed.Excerpts[0].OriginID != "old-01" {
		t.Fatal("external ID changed")
	}
	next.Context.Header.Seed.Excerpts[0].Text = "mutated output"
	if first.Context.Header.Seed.Excerpts[0].Text != lines[0] {
		t.Fatal("caller/output alias")
	}
}
func TestDirectedContextRelativeAndScopeAdmission(t *testing.T) {
	text := "before\ncall reader\nafter\ncall reader\nend"
	r := dcFixture("a.txt", text, d.DCTarget{Kind: "file", Path: "a.txt"})
	r.Budget.AdditionalBytes = 1
	first := dcCall(t, r)
	scope := first.Context.Rounds[0].ScopesAdded[0].ID
	r.Budget.AdditionalBytes = 8192
	r = dcContinue(r, first.Context, "read", d.DCTarget{Kind: "range", Path: "a.txt", StartLine: 2, EndLine: 4})
	middle := dcCall(t, r)
	anchor := middle.Context.Rounds[1].ExcerptsAdded[0].ID
	relative := d.DCTarget{Kind: "relative", ScopeID: scope, AnchorExcerptID: anchor, AnchorText: "call reader", Side: "before"}
	r = dcContinue(r, middle.Context, "read", relative)
	ambiguous := dcCall(t, r)
	if ambiguous.TargetResults[0].Status != "AMBIGUOUS" || len(ambiguous.TargetResults[0].Candidates) != 2 {
		t.Fatal("anchor ambiguity")
	}
	line := 2
	relative.AnchorLine = &line
	r = dcContinue(r, middle.Context, "read", relative)
	before := dcCall(t, r)
	if before.Costs.NewExcerptBytes != len("before\n") || before.Context.Rounds[2].ExcerptsAdded[0].StartLine != 1 {
		t.Fatal("before reader", before)
	}
	relative.Side = "after"
	r = dcContinue(r, before.Context, "read", relative)
	after := dcCall(t, r)
	if after.Context.Rounds[3].ExcerptsAdded[0].Text != "end" {
		t.Fatal("EOF preservation")
	}
	r = dcContinue(r, after.Context, "read", d.DCTarget{Kind: "range", Path: "other.txt", StartLine: 1, EndLine: 1})
	if dcCall(t, r).TargetResults[0].Status != "SCOPE_EXTENSION_REQUIRED" {
		t.Fatal("implicit scope expansion")
	}
	relative.AnchorExcerptID = "dex_" + strings.Repeat("0", 64)
	r = dcContinue(r, after.Context, "read", relative)
	if dcCall(t, r).TargetResults[0].Status != "NOT_FOUND" {
		t.Fatal("anchor searched outside retained context")
	}
}
func TestDirectedContextBudgetsStopsAndNoops(t *testing.T) {
	for _, n := range []int{2, 3, 4} {
		r := dcFixture("a.txt", "abc", d.DCTarget{Kind: "file", Path: "a.txt"})
		r.Budget.AdditionalBytes = n
		report := dcCall(t, r)
		want := 0
		if n >= 3 {
			want = 3
		}
		if report.Costs.NewExcerptBytes != want {
			t.Fatal("inclusive budget", n)
		}
	}
	r := dcFixture("a.txt", "a\nb\n", d.DCTarget{Kind: "range", Path: "a.txt", StartLine: 1, EndLine: 1}, d.DCTarget{Kind: "range", Path: "a.txt", StartLine: 2, EndLine: 2})
	r.Budget.NewExcerpts = 1
	one := dcCall(t, r)
	if one.Costs.NewExcerpts != 1 || one.StopReason != "ADDITIONAL_EXCERPT_LIMIT" {
		t.Fatal(one)
	}
	r.SessionLimits.TotalBytes = 1
	limited := dcCall(t, r)
	if limited.ExecutionState != "LIMIT_REACHED" || limited.TargetResults[1].Status != "NOT_ATTEMPTED" {
		t.Fatal("session stop", limited)
	}
	r = dcFixture("a.txt", "a", d.DCTarget{Kind: "file", Path: "a.txt"})
	r.SessionLimits.Rounds = 3
	first := dcCall(t, r)
	for i := 0; i < 2; i++ {
		r = dcContinue(r, first.Context, "read", d.DCTarget{Kind: "scope", ScopeID: first.Context.Rounds[0].ScopesAdded[0].ID})
		first = dcCall(t, r)
		if first.ExecutionState != "NO_NEW_CONTEXT" {
			t.Fatal("no-op")
		}
	}
	r.Previous = &first.Context
	last := dcCall(t, r)
	if last.RoundIndex != nil || last.StopReason != "SESSION_ROUND_LIMIT" || !reflect.DeepEqual(last.Context, first.Context) {
		t.Fatal("history truncated")
	}
	r = dcFixture("a.txt", "a\nb", d.DCTarget{Kind: "range", Path: "a.txt", StartLine: 1, EndLine: 1}, d.DCTarget{Kind: "range", Path: "a.txt", StartLine: 2, EndLine: 2})
	r.SessionLimits.TotalScopes = 1
	scopeStop := dcCall(t, r)
	if scopeStop.Costs.NewExcerpts != 1 || scopeStop.StopReason != "SESSION_SCOPE_LIMIT" {
		t.Fatal("scope limit", scopeStop)
	}
}
func TestDirectedContextIntegrityAndWork(t *testing.T) {
	r := dcFixture("a.go", "package p\nfunc F() {}\n", d.DCTarget{Kind: "symbol", Path: "a.go", Name: "F"})
	first := dcCall(t, r)
	changes := []func(*d.DCContext){func(c *d.DCContext) { c.Rounds[0].Index = 2 }, func(c *d.DCContext) { c.Rounds[0].Usage.TotalExcerptBytes++ }, func(c *d.DCContext) { c.Rounds[0].ExcerptsAdded[0].Text = "false" }, func(c *d.DCContext) { c.Rounds[0].ScopesAdded[0].StartLine = 1 }, func(c *d.DCContext) { c.ID = "dctx_" + strings.Repeat("0", 64) }, func(c *d.DCContext) { c.Header.SourceManifest[0].SizeBytes++ }}
	for i, change := range changes {
		c := dcClone(first.Context)
		change(&c)
		q := dcContinue(r, c, "read", d.DCTarget{Kind: "scope", ScopeID: first.Context.Rounds[0].ScopesAdded[0].ID})
		if _, e := DeepenInsightContext(context.Background(), q); !errors.Is(e, d.ErrIntegrity) {
			t.Fatalf("tamper %d: %v", i, e)
		}
	}
	q := dcContinue(r, first.Context, "read", d.DCTarget{Kind: "scope", ScopeID: first.Context.Rounds[0].ScopesAdded[0].ID})
	q.Budget.ParseBytes = 1
	if _, e := DeepenInsightContext(context.Background(), q); !errors.Is(e, d.ErrDirectedContextWorkLimit) {
		t.Fatal("unvalidated previous admitted", e)
	}
	r.Budget.ParseBytes = 1
	limited := dcCall(t, r)
	if limited.ExecutionState != "LIMIT_REACHED" || limited.StopReason != "PARSE_BYTE_LIMIT" || limited.Costs.ParseBytes != 0 {
		t.Fatal(limited)
	}
	r.Budget.ParseBytes = 1048576
	r.Budget.ASTNodes = 1
	limited = dcCall(t, r)
	if limited.StopReason != "AST_NODE_LIMIT" {
		t.Fatal(limited.StopReason)
	}
	r.Source.Files[0].Content += "// changed"
	if _, e := DeepenInsightContext(context.Background(), r); !errors.Is(e, d.ErrIntegrity) {
		t.Fatal("hash mismatch", e)
	}
	ctx, cancel := context.WithCancel(context.Background())
	cancel()
	if _, e := DeepenInsightContext(ctx, r); !errors.Is(e, context.Canceled) {
		t.Fatal(e)
	}
}
func TestDirectedContextAmbiguityOverlapAndTextOrigins(t *testing.T) {
	defs := "package p\n"
	for i := 0; i < 10; i++ {
		defs += fmt.Sprintf("func (T%d) Run() {}\n", i)
	}
	r := dcFixture("a.go", defs, d.DCTarget{Kind: "symbol", Path: "a.go", Name: "Run"})
	report := dcCall(t, r)
	if report.TargetResults[0].Status != "AMBIGUOUS" || len(report.TargetResults[0].Candidates) != 8 || !report.TargetResults[0].CandidatesTruncated {
		t.Fatal("diagnostic limit")
	}
	receiver := "T9"
	r.Targets[0].Receiver = &receiver
	if dcCall(t, r).Context.Rounds[0].ScopesAdded[0].StartLine != 11 {
		t.Fatal("resolution truncated to eight")
	}
	r = dcFixture("a.txt", "x\ny\nz", d.DCTarget{Kind: "range", Path: "a.txt", StartLine: 1, EndLine: 2}, d.DCTarget{Kind: "range", Path: "a.txt", StartLine: 2, EndLine: 3}, d.DCTarget{Kind: "range", Path: "a.txt", StartLine: 1, EndLine: 2})
	report = dcCall(t, r)
	if report.Costs.TotalExcerptBytes != 5 || report.Costs.NewExcerpts != 2 || report.Costs.NewScopes != 2 {
		t.Fatal("overlap charged twice", report.Costs)
	}
	r = dcFixture("a.txt", "same", d.DCTarget{Kind: "file", Path: "a.txt"}, d.DCTarget{Kind: "file", Path: "b.txt"})
	r.Source.Files = append(r.Source.Files, d.DCFile{Path: "b.txt", Content: "same", ContentSHA256: d.DirectedContentHash("same")})
	report = dcCall(t, r)
	if report.Costs.NewExcerptBytes != 8 || report.Context.Rounds[0].ExcerptsAdded[0].ID == report.Context.Rounds[0].ExcerptsAdded[1].ID {
		t.Fatal("origins deduplicated")
	}
}
func TestDirectedContextAdmissionAndDiagnostics(t *testing.T) {
	for _, c := range []struct{ path, text, kind, want string }{{"a.txt", "", "file", "EMPTY_FILE"}, {"a.txt", "hello", "symbol", "UNSUPPORTED_LANGUAGE"}, {"a.go", "package p\nfunc (", "symbol", "PARSE_ERROR"}} {
		target := d.DCTarget{Kind: c.kind, Path: c.path}
		if c.kind == "symbol" {
			target.Name = "F"
		}
		if got := dcCall(t, dcFixture(c.path, c.text, target)).TargetResults[0].Status; got != c.want {
			t.Fatal(got, c.want)
		}
	}
	r := dcFixture("a.txt", "hello", d.DCTarget{Kind: "file", Path: "missing.txt"})
	if dcCall(t, r).TargetResults[0].Status != "SOURCE_NOT_PROVIDED" {
		t.Fatal("absent pool")
	}
	for _, change := range []func(*d.InsightDirectedContextRequest){func(r *d.InsightDirectedContextRequest) { r.Source.Files[0].Path = "../a.txt" }, func(r *d.InsightDirectedContextRequest) { r.Intent.Question = " " }, func(r *d.InsightDirectedContextRequest) { r.Budget.AdditionalBytes = 0 }, func(r *d.InsightDirectedContextRequest) { r.Source.Files[0].Content = string([]byte{0xff}) }} {
		q := r
		q.Source.Files = append([]d.DCFile{}, r.Source.Files...)
		change(&q)
		if _, e := DeepenInsightContext(context.Background(), q); !errors.Is(e, d.ErrInvalidRunInput) {
			t.Fatal(e)
		}
	}
}

func TestDirectedContextSizeStopsWithoutDroppingSeed(t *testing.T) {
	path := strings.Repeat("p", 480) + ".txt"
	line := strings.Repeat("x", 300) + "\n"
	text := strings.Repeat(line, 128)
	r := dcFixture(path, text, d.DCTarget{Kind: "file", Path: path})
	r.SessionLimits = d.DCSessionLimits{TotalBytes: 65536, TotalExcerpts: 128, TotalScopes: 32, Rounds: 16}
	r.Intent = d.DCIntent{Question: strings.Repeat("q", 1000), FocusQuestion: strings.Repeat("f", 1000), Gap: strings.Repeat("g", 1500), CompletionCondition: strings.Repeat("c", 1500)}
	r.Seed = &d.DCSeedInput{Origin: d.DCOrigin{Label: "Seed", Reference: "bounded-size"}, Scopes: []d.DCSeedScopeInput{{Path: path, StartLine: 1, EndLine: 128}}, Excerpts: []d.DCSeedExcerptInput{}}
	for i := 1; i <= 128; i++ {
		r.Seed.Excerpts = append(r.Seed.Excerpts, d.DCSeedExcerptInput{Path: path, ContentSHA256: d.DirectedContentHash(text), StartLine: i, EndLine: i, Text: line})
	}
	r.Targets = []d.DCTarget{}
	for i := 0; i < 8; i++ {
		r.Targets = append(r.Targets, d.DCTarget{Kind: "file", Path: path})
	}
	report := dcCall(t, r)
	stopped := false
	for i := 0; i < 15; i++ {
		prior := dcClone(report.Context)
		r = dcContinue(r, report.Context, "extend", r.Targets...)
		report = dcCall(t, r)
		if report.RoundIndex == nil {
			if report.StopReason != "CONTEXT_SIZE_LIMIT" || !reflect.DeepEqual(prior, report.Context) {
				t.Fatal("metadata stop discarded history")
			}
			stopped = true
			break
		}
	}
	if !stopped {
		t.Fatal("expected bounded metadata stop")
	}
}
func TestDirectedSeedInvalidAndSessionImmutable(t *testing.T) {
	r := dcFixture("a.txt", "a\nb\n", d.DCTarget{Kind: "file", Path: "a.txt"})
	r.Seed = &d.DCSeedInput{Origin: d.DCOrigin{Label: "Imported", Reference: "original"}, Scopes: []d.DCSeedScopeInput{{Path: "a.txt", StartLine: 1, EndLine: 2}}, Excerpts: []d.DCSeedExcerptInput{{Path: "a.txt", ContentSHA256: r.Source.Files[0].ContentSHA256, StartLine: 1, EndLine: 1, Text: "a\n"}}}
	first := dcCall(t, r)
	q := dcContinue(r, first.Context, "read", d.DCTarget{Kind: "scope", ScopeID: first.Context.Header.Seed.Scopes[0].ID})
	q.SessionLimits.TotalBytes++
	if _, e := DeepenInsightContext(context.Background(), q); !errors.Is(e, d.ErrIntegrity) {
		t.Fatal("limit reset", e)
	}
	q = dcContinue(r, first.Context, "read", d.DCTarget{Kind: "scope", ScopeID: first.Context.Header.Seed.Scopes[0].ID})
	q.Source.Files = append([]d.DCFile{}, q.Source.Files...)
	q.Source.Files[0].Content = "new snapshot"
	q.Source.Files[0].ContentSHA256 = d.DirectedContentHash("new snapshot")
	if _, e := DeepenInsightContext(context.Background(), q); !errors.Is(e, d.ErrIntegrity) {
		t.Fatal("snapshot drift", e)
	}
	r.Seed.Excerpts = append(r.Seed.Excerpts, r.Seed.Excerpts[0])
	if _, e := DeepenInsightContext(context.Background(), r); !errors.Is(e, d.ErrIntegrity) {
		t.Fatal("overlapping seed", e)
	}
}

func TestDirectedNumericBoundaries(t *testing.T) {
	fields := []struct {
		name string
		max  int
		set  func(*d.InsightDirectedContextRequest, int)
	}{
		{"additional_bytes", 32768, func(r *d.InsightDirectedContextRequest, n int) { r.Budget.AdditionalBytes = n }},
		{"new_excerpts", 16, func(r *d.InsightDirectedContextRequest, n int) { r.Budget.NewExcerpts = n }},
		{"parse_bytes", 1048576, func(r *d.InsightDirectedContextRequest, n int) { r.Budget.ParseBytes = n }},
		{"ast_nodes", 100000, func(r *d.InsightDirectedContextRequest, n int) { r.Budget.ASTNodes = n }},
		{"total_bytes", 65536, func(r *d.InsightDirectedContextRequest, n int) { r.SessionLimits.TotalBytes = n }},
		{"total_excerpts", 128, func(r *d.InsightDirectedContextRequest, n int) { r.SessionLimits.TotalExcerpts = n }},
		{"total_scopes", 32, func(r *d.InsightDirectedContextRequest, n int) { r.SessionLimits.TotalScopes = n }},
		{"rounds", 16, func(r *d.InsightDirectedContextRequest, n int) { r.SessionLimits.Rounds = n }},
	}
	for _, f := range fields {
		t.Run(f.name, func(t *testing.T) {
			for _, n := range []int{0, 1, f.max, f.max + 1} {
				r := dcFixture("a.txt", "a", d.DCTarget{Kind: "file", Path: "a.txt"})
				f.set(&r, n)
				_, e := DeepenInsightContext(context.Background(), r)
				valid := n >= 1 && n <= f.max
				if valid && e != nil || !valid && !errors.Is(e, d.ErrInvalidRunInput) {
					t.Fatalf("%d: %v", n, e)
				}
			}
		})
	}
	line := strings.Repeat("x", 32767) + "\n"
	text := line + line
	r := dcFixture("a.txt", text, d.DCTarget{Kind: "range", Path: "a.txt", StartLine: 2, EndLine: 2})
	r.SessionLimits.TotalBytes = 65536
	r.Budget.AdditionalBytes = 32768
	r.Seed = &d.DCSeedInput{Origin: d.DCOrigin{Label: "Seed", Reference: "byte-boundary"}, Scopes: []d.DCSeedScopeInput{{Path: "a.txt", StartLine: 1, EndLine: 2}}, Excerpts: []d.DCSeedExcerptInput{{Path: "a.txt", ContentSHA256: r.Source.Files[0].ContentSHA256, StartLine: 1, EndLine: 1, Text: line}}}
	report := dcCall(t, r)
	if report.Costs.TotalExcerptBytes != 65536 || report.Costs.NewExcerptBytes != 32768 {
		t.Fatal(report.Costs)
	}
}
func TestDirectedSourceAndTargetBoundaries(t *testing.T) {
	for _, n := range []int{256 << 10, (256 << 10) + 1} {
		text := strings.Repeat("x", n)
		r := dcFixture("a.txt", text, d.DCTarget{Kind: "file", Path: "a.txt"})
		_, e := DeepenInsightContext(context.Background(), r)
		if n == 256<<10 && e != nil || n > 256<<10 && !errors.Is(e, d.ErrInvalidRunInput) {
			t.Fatal(n, e)
		}
	}
	r := dcFixture("a.txt", strings.Repeat("x", 256<<10), d.DCTarget{Kind: "file", Path: "a.txt"})
	for _, p := range []string{"b.txt", "c.txt", "d.txt"} {
		r.Source.Files = append(r.Source.Files, d.DCFile{Path: p, Content: r.Source.Files[0].Content, ContentSHA256: r.Source.Files[0].ContentSHA256})
	}
	if dcCall(t, r).Costs.SourceBytesValidated != 1<<20 {
		t.Fatal("source pool size")
	}
	r.Source.Files = append(r.Source.Files, d.DCFile{Path: "e.txt", Content: "x", ContentSHA256: d.DirectedContentHash("x")})
	if _, e := DeepenInsightContext(context.Background(), r); !errors.Is(e, d.ErrInvalidRunInput) {
		t.Fatal("fifth source", e)
	}
	r = dcFixture("a.txt", "x", d.DCTarget{Kind: "file", Path: "a.txt"})
	for len(r.Targets) < 8 {
		r.Targets = append(r.Targets, r.Targets[0])
	}
	dcCall(t, r)
	r.Targets = append(r.Targets, r.Targets[0])
	if _, e := DeepenInsightContext(context.Background(), r); !errors.Is(e, d.ErrInvalidRunInput) {
		t.Fatal("ninth target", e)
	}
}
func TestDirectedHistoricalWorkDiagnosticDoesNotRequireReparse(t *testing.T) {
	r := dcFixture("a.go", "package p\nfunc F() {}", d.DCTarget{Kind: "symbol", Path: "a.go", Name: "F"})
	r.Budget.ParseBytes = 1
	first := dcCall(t, r)
	r = dcContinue(r, first.Context, "extend", d.DCTarget{Kind: "range", Path: "a.go", StartLine: 1, EndLine: 1})
	second := dcCall(t, r)
	if second.Costs.ParseBytes != 0 || second.Costs.NewExcerpts != 1 {
		t.Fatal("historical diagnostic re-executed", second.Costs)
	}
}

func TestDirectedResealingDoesNotAuthorizeFalseStateOrScope(t *testing.T) {
	r := dcFixture("a.go", "package p\nfunc F() {}\n", d.DCTarget{Kind: "symbol", Path: "a.go", Name: "F"})
	first := dcCall(t, r)
	c := dcClone(first.Context)
	c.Rounds[0].ExecutionState = "PARTIAL"
	c.ID, _ = d.DirectedContextID(c)
	q := dcContinue(r, c, "read", d.DCTarget{Kind: "scope", ScopeID: c.Rounds[0].ScopesAdded[0].ID})
	if _, e := DeepenInsightContext(context.Background(), q); !errors.Is(e, d.ErrIntegrity) {
		t.Fatal("resealed operational inconsistency", e)
	}
	c = dcClone(first.Context)
	c.Rounds[0].Targets[0].Name = "Missing"
	c.Rounds[0].RequestSHA256, _ = d.DirectedRequestHash(c.Header, nil, "start", c.Rounds[0].Intent, c.Rounds[0].Targets, c.Rounds[0].Budget)
	c.ID, _ = d.DirectedContextID(c)
	q = dcContinue(r, c, "read", d.DCTarget{Kind: "scope", ScopeID: c.Rounds[0].ScopesAdded[0].ID})
	if _, e := DeepenInsightContext(context.Background(), q); !errors.Is(e, d.ErrIntegrity) {
		t.Fatal("resealed unrelated scope", e)
	}
}

func TestDirectedRelativeAnchorUsesScopeIntersection(t *testing.T) {
	text := "package p\n// call reader\nfunc F() {\n // call reader\n}\n"
	r := dcFixture("a.go", text, d.DCTarget{Kind: "file", Path: "a.go"})
	first := dcCall(t, r)
	r = dcContinue(r, first.Context, "extend", d.DCTarget{Kind: "symbol", Path: "a.go", Name: "F"})
	second := dcCall(t, r)
	r = dcContinue(r, second.Context, "read", d.DCTarget{Kind: "relative", ScopeID: second.Context.Rounds[1].ScopesAdded[0].ID, AnchorExcerptID: first.Context.Rounds[0].ExcerptsAdded[0].ID, AnchorText: "// call reader", Side: "before"})
	third := dcCall(t, r)
	if third.ExecutionState != "NO_NEW_CONTEXT" || third.TargetResults[0].Status != "ALREADY_COVERED" {
		t.Fatal("delivered file excerpt cannot anchor function scope", third)
	}
}

func TestDirectedIdentityAndTargetPriority(t *testing.T) {
	r := dcFixture("a.txt", "aaaa", d.DCTarget{Kind: "file", Path: "a.txt"}, d.DCTarget{Kind: "file", Path: "b.txt"})
	r.Source.Files = append(r.Source.Files, d.DCFile{Path: "b.txt", Content: "bbbb", ContentSHA256: d.DirectedContentHash("bbbb")})
	r.Budget.AdditionalBytes = 4
	first := dcCall(t, r)
	again := dcCall(t, r)
	if !reflect.DeepEqual(first, again) {
		t.Fatal("non-deterministic replay")
	}
	r.Source.Files[0], r.Source.Files[1] = r.Source.Files[1], r.Source.Files[0]
	permuted := dcCall(t, r)
	if !reflect.DeepEqual(first, permuted) {
		t.Fatal("source manifest not normalized")
	}
	r.Targets[0], r.Targets[1] = r.Targets[1], r.Targets[0]
	reverse := dcCall(t, r)
	if reverse.Context.ID == first.Context.ID || first.Context.Rounds[0].ExcerptsAdded[0].Path != "a.txt" || reverse.Context.Rounds[0].ExcerptsAdded[0].Path != "b.txt" {
		t.Fatal("target order lost")
	}
}
