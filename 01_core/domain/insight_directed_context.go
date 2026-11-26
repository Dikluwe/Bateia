/**
 * Crystalline Lineage
 * @prompt 00_nucleo/prompts/01_core/domain/insight_directed_context.md
 * @layer L1
 * @updated 2026-11-16
 */
package domain

import (
	"bytes"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"reflect"
	"regexp"
	"strconv"
	"strings"
	"unicode/utf8"
)

const (
	DirectedRequestVersion  = "insight-directed-request-v1"
	DirectedContextVersion  = "insight-directed-context-v1"
	DirectedReportVersion   = "insight-directed-report-v1"
	DirectedPolicy          = "offline-go-whole-gaps-v1"
	DirectedMaxInputBytes   = 4 << 20
	DirectedMaxContextBytes = 256 << 10
	DirectedMaxReportBytes  = 1 << 20
)

var (
	ErrDirectedContextWorkLimit   = errors.New("directed context admission work limit")
	ErrDirectedContextOutputLimit = errors.New("directed context output limit")
)

type DCRepository struct {
	Owner  string `json:"owner" dcmin:"1" dcmax:"100"`
	Repo   string `json:"repo" dcmin:"1" dcmax:"100"`
	Commit string `json:"commit" dcpattern:"^(?:[0-9a-f]{40}|[0-9a-f]{64})$"`
}

type DCFile struct {
	Path          string `json:"path" dcmin:"1" dcmax:"512"`
	Content       string `json:"content" dcmin:"0" dcmax:"262144"`
	ContentSHA256 string `json:"content_sha256" dcpattern:"^[0-9a-f]{64}$"`
}

type DCSource struct {
	Repository DCRepository `json:"repository"`
	Files      []DCFile     `json:"files" dcmin:"1" dcmax:"4"`
}

type DCManifestItem struct {
	Path          string `json:"path" dcmin:"1" dcmax:"512"`
	ContentSHA256 string `json:"content_sha256" dcpattern:"^[0-9a-f]{64}$"`
	SizeBytes     int    `json:"size_bytes" dcmin:"0" dcmax:"262144"`
}

type DCIntent struct {
	Question            string `json:"question" dcmin:"1" dcmax:"1000"`
	FocusQuestion       string `json:"focus_question" dcmin:"1" dcmax:"1000"`
	Gap                 string `json:"gap" dcmin:"1" dcmax:"1500"`
	CompletionCondition string `json:"completion_condition" dcmin:"1" dcmax:"1500"`
}

type DCSessionLimits struct {
	TotalBytes    int `json:"total_bytes" dcmin:"1" dcmax:"65536"`
	TotalExcerpts int `json:"total_excerpts" dcmin:"1" dcmax:"128"`
	TotalScopes   int `json:"total_scopes" dcmin:"1" dcmax:"32"`
	Rounds        int `json:"rounds" dcmin:"1" dcmax:"16"`
}

type DCBudget struct {
	AdditionalBytes int `json:"additional_bytes" dcmin:"1" dcmax:"32768"`
	NewExcerpts     int `json:"new_excerpts" dcmin:"1" dcmax:"16"`
	ParseBytes      int `json:"parse_bytes" dcmin:"1" dcmax:"1048576"`
	ASTNodes        int `json:"ast_nodes" dcmin:"1" dcmax:"100000"`
}

type DCRange struct {
	StartLine int `json:"start_line" dcmin:"1" dcmax:"262144"`
	EndLine   int `json:"end_line" dcmin:"1" dcmax:"262144"`
}

type DCScope struct {
	ID            string  `json:"id" dcpattern:"^dscope_[0-9a-f]{64}$"`
	Kind          string  `json:"kind" dcenum:"FILE|SYMBOL|RANGE"`
	Path          string  `json:"path" dcmin:"1" dcmax:"512"`
	ContentSHA256 string  `json:"content_sha256" dcpattern:"^[0-9a-f]{64}$"`
	StartLine     int     `json:"start_line" dcmin:"1" dcmax:"262144"`
	EndLine       int     `json:"end_line" dcmin:"1" dcmax:"262144"`
	Name          *string `json:"name" dcmin:"1" dcmax:"128"`
	Receiver      *string `json:"receiver" dcmin:"1" dcmax:"128"`
	Method        string  `json:"method" dcenum:"FILE_LINES|GO_AST|EXPLICIT_RANGE|SUPPLIED_RANGE"`
}

type DCExcerpt struct {
	ID            string  `json:"id" dcpattern:"^dex_[0-9a-f]{64}$"`
	Path          string  `json:"path" dcmin:"1" dcmax:"512"`
	ContentSHA256 string  `json:"content_sha256" dcpattern:"^[0-9a-f]{64}$"`
	StartLine     int     `json:"start_line" dcmin:"1" dcmax:"262144"`
	EndLine       int     `json:"end_line" dcmin:"1" dcmax:"262144"`
	Text          string  `json:"text" dcmin:"1" dcmax:"65536"`
	OriginID      *string `json:"origin_id" dcmin:"1" dcmax:"128"`
}

type DCSeedScopeInput struct {
	Path      string `json:"path" dcmin:"1" dcmax:"512"`
	StartLine int    `json:"start_line" dcmin:"1" dcmax:"262144"`
	EndLine   int    `json:"end_line" dcmin:"1" dcmax:"262144"`
}

type DCSeedExcerptInput struct {
	Path          string  `json:"path" dcmin:"1" dcmax:"512"`
	ContentSHA256 string  `json:"content_sha256" dcpattern:"^[0-9a-f]{64}$"`
	StartLine     int     `json:"start_line" dcmin:"1" dcmax:"262144"`
	EndLine       int     `json:"end_line" dcmin:"1" dcmax:"262144"`
	Text          string  `json:"text" dcmin:"1" dcmax:"65536"`
	OriginID      *string `json:"origin_id" dcmin:"1" dcmax:"128"`
}

type DCOrigin struct {
	Label     string `json:"label" dcmin:"1" dcmax:"120"`
	Reference string `json:"reference" dcmin:"1" dcmax:"256"`
}

type DCSeedInput struct {
	Origin   DCOrigin             `json:"origin"`
	Scopes   []DCSeedScopeInput   `json:"scopes" dcmin:"1" dcmax:"16"`
	Excerpts []DCSeedExcerptInput `json:"excerpts" dcmin:"1" dcmax:"128"`
}

type DCSeed struct {
	Origin   DCOrigin    `json:"origin"`
	Scopes   []DCScope   `json:"scopes" dcmin:"1" dcmax:"16"`
	Excerpts []DCExcerpt `json:"excerpts" dcmin:"1" dcmax:"128"`
}

type DCUnitHint struct {
	Path      string  `json:"path" dcmin:"1" dcmax:"512"`
	StartLine int     `json:"start_line" dcmin:"1" dcmax:"262144"`
	EndLine   int     `json:"end_line" dcmin:"1" dcmax:"262144"`
	Name      *string `json:"name" dcmin:"1" dcmax:"128"`
	Receiver  *string `json:"receiver" dcmin:"1" dcmax:"128"`
	Method    string  `json:"method" dcenum:"GO_AST|FILE_LINES|EXPLICIT_RANGE|RETAINED_ANCHOR"`
}

type DCTargetResult struct {
	TargetIndex         int          `json:"target_index" dcmin:"0" dcmax:"7"`
	Status              string       `json:"status" dcenum:"COMPLETE|PARTIAL|ALREADY_COVERED|NOT_FOUND|AMBIGUOUS|UNSUPPORTED_LANGUAGE|PARSE_ERROR|SOURCE_NOT_PROVIDED|SCOPE_EXTENSION_REQUIRED|WORK_LIMIT|NOT_ATTEMPTED|EMPTY_FILE"`
	ScopeID             *string      `json:"scope_id" dcpattern:"^dscope_[0-9a-f]{64}$"`
	ExcerptIDs          []string     `json:"excerpt_ids" dcmin:"0" dcmax:"128"`
	Candidates          []DCUnitHint `json:"candidates" dcmin:"0" dcmax:"8"`
	CandidatesTruncated bool         `json:"candidates_truncated"`
	Reason              string       `json:"reason" dcenum:"TARGETS_PROCESSED|NO_NEW_CONTENT|ADDITIONAL_BYTE_LIMIT|ADDITIONAL_EXCERPT_LIMIT|SESSION_BYTE_LIMIT|SESSION_EXCERPT_LIMIT|SESSION_SCOPE_LIMIT|SESSION_ROUND_LIMIT|CONTEXT_SIZE_LIMIT|PARSE_BYTE_LIMIT|AST_NODE_LIMIT|TARGET_UNAVAILABLE"`
}

type DCUsage struct {
	NewExcerptBytes   int `json:"new_excerpt_bytes" dcmin:"0" dcmax:"32768"`
	TotalExcerptBytes int `json:"total_excerpt_bytes" dcmin:"0" dcmax:"65536"`
	NewExcerpts       int `json:"new_excerpts" dcmin:"0" dcmax:"16"`
	TotalExcerpts     int `json:"total_excerpts" dcmin:"0" dcmax:"128"`
	NewScopes         int `json:"new_scopes" dcmin:"0" dcmax:"8"`
	TotalScopes       int `json:"total_scopes" dcmin:"0" dcmax:"32"`
}

type DCCosts struct {
	NewExcerptBytes      int `json:"new_excerpt_bytes" dcmin:"0" dcmax:"32768"`
	TotalExcerptBytes    int `json:"total_excerpt_bytes" dcmin:"0" dcmax:"65536"`
	NewExcerpts          int `json:"new_excerpts" dcmin:"0" dcmax:"16"`
	TotalExcerpts        int `json:"total_excerpts" dcmin:"0" dcmax:"128"`
	NewScopes            int `json:"new_scopes" dcmin:"0" dcmax:"8"`
	TotalScopes          int `json:"total_scopes" dcmin:"0" dcmax:"32"`
	SourceBytesValidated int `json:"source_bytes_validated" dcmin:"0" dcmax:"1048576"`
	ParseBytes           int `json:"parse_bytes" dcmin:"0" dcmax:"1048576"`
	ASTNodes             int `json:"ast_nodes" dcmin:"0" dcmax:"100000"`
}

type DCHeader struct {
	PolicyID       string           `json:"policy_id" dcenum:"offline-go-whole-gaps-v1"`
	Repository     DCRepository     `json:"repository"`
	SourceManifest []DCManifestItem `json:"source_manifest" dcmin:"1" dcmax:"4"`
	SourceID       string           `json:"source_id" dcpattern:"^dsource_[0-9a-f]{64}$"`
	RootQuestion   string           `json:"root_question" dcmin:"1" dcmax:"1000"`
	SessionLimits  DCSessionLimits  `json:"session_limits"`
	Seed           *DCSeed          `json:"seed"`
}

type DCRound struct {
	Index           int              `json:"index" dcmin:"1" dcmax:"16"`
	ParentContextID *string          `json:"parent_context_id" dcpattern:"^dctx_[0-9a-f]{64}$"`
	RequestSHA256   string           `json:"request_sha256" dcpattern:"^[0-9a-f]{64}$"`
	Operation       string           `json:"operation" dcenum:"start|read|extend"`
	Intent          DCIntent         `json:"intent"`
	Targets         []DCTarget       `json:"targets" dcmin:"1" dcmax:"8"`
	Budget          DCBudget         `json:"budget"`
	ScopesAdded     []DCScope        `json:"scopes_added" dcmin:"0" dcmax:"8"`
	ExcerptsAdded   []DCExcerpt      `json:"excerpts_added" dcmin:"0" dcmax:"16"`
	Usage           DCUsage          `json:"usage"`
	TargetResults   []DCTargetResult `json:"target_results" dcmin:"1" dcmax:"8"`
	ExecutionState  string           `json:"execution_state" dcenum:"COMPLETED|PARTIAL|NO_NEW_CONTEXT|LIMIT_REACHED"`
	StopReason      string           `json:"stop_reason" dcenum:"TARGETS_PROCESSED|NO_NEW_CONTENT|ADDITIONAL_BYTE_LIMIT|ADDITIONAL_EXCERPT_LIMIT|SESSION_BYTE_LIMIT|SESSION_EXCERPT_LIMIT|SESSION_SCOPE_LIMIT|SESSION_ROUND_LIMIT|CONTEXT_SIZE_LIMIT|PARSE_BYTE_LIMIT|AST_NODE_LIMIT|TARGET_UNAVAILABLE"`
}

type DCContext struct {
	SchemaVersion string    `json:"schema_version" dcenum:"insight-directed-context-v1"`
	Header        DCHeader  `json:"header"`
	Rounds        []DCRound `json:"rounds" dcmin:"1" dcmax:"16"`
	ID            string    `json:"id" dcpattern:"^dctx_[0-9a-f]{64}$"`
}

type InsightDirectedContextRequest struct {
	SchemaVersion string          `json:"schema_version" dcenum:"insight-directed-request-v1"`
	PolicyID      string          `json:"policy_id" dcenum:"offline-go-whole-gaps-v1"`
	Operation     string          `json:"operation" dcenum:"start|read|extend"`
	Intent        DCIntent        `json:"intent"`
	Source        DCSource        `json:"source"`
	Seed          *DCSeedInput    `json:"seed"`
	Previous      *DCContext      `json:"previous"`
	SessionLimits DCSessionLimits `json:"session_limits"`
	Targets       []DCTarget      `json:"targets" dcmin:"1" dcmax:"8"`
	Budget        DCBudget        `json:"budget"`
}

type DCCoverage struct {
	ScopeID string    `json:"scope_id" dcpattern:"^dscope_[0-9a-f]{64}$"`
	State   string    `json:"state" dcenum:"COMPLETE|PARTIAL"`
	Missing []DCRange `json:"missing" dcmin:"0" dcmax:"129"`
}

type InsightDirectedContextReport struct {
	SchemaVersion     string           `json:"schema_version" dcenum:"insight-directed-report-v1"`
	RequestSHA256     string           `json:"request_sha256" dcpattern:"^[0-9a-f]{64}$"`
	PreviousContextID *string          `json:"previous_context_id" dcpattern:"^dctx_[0-9a-f]{64}$"`
	RoundIndex        *int             `json:"round_index" dcmin:"1" dcmax:"16"`
	ExecutionState    string           `json:"execution_state" dcenum:"COMPLETED|PARTIAL|NO_NEW_CONTEXT|LIMIT_REACHED"`
	StopReason        string           `json:"stop_reason" dcenum:"TARGETS_PROCESSED|NO_NEW_CONTENT|ADDITIONAL_BYTE_LIMIT|ADDITIONAL_EXCERPT_LIMIT|SESSION_BYTE_LIMIT|SESSION_EXCERPT_LIMIT|SESSION_SCOPE_LIMIT|SESSION_ROUND_LIMIT|CONTEXT_SIZE_LIMIT|PARSE_BYTE_LIMIT|AST_NODE_LIMIT|TARGET_UNAVAILABLE"`
	Context           DCContext        `json:"context"`
	ScopeCoverage     []DCCoverage     `json:"scope_coverage" dcmin:"0" dcmax:"32"`
	TargetResults     []DCTargetResult `json:"target_results" dcmin:"0" dcmax:"8"`
	Costs             DCCosts          `json:"costs"`
	SemanticState     string           `json:"semantic_state" dcenum:"NOT_ASSESSED"`
	EffectState       string           `json:"effect_state" dcenum:"UNVERIFIED"`
}

// DCTarget is a discriminated selector; only fields belonging to Kind are encoded.
type DCTarget struct {
	Kind            string  `json:"kind"`
	Path            string  `json:"path,omitempty"`
	Name            string  `json:"name,omitempty"`
	Receiver        *string `json:"receiver,omitempty"`
	StartLine       int     `json:"start_line,omitempty"`
	EndLine         int     `json:"end_line,omitempty"`
	ScopeID         string  `json:"scope_id,omitempty"`
	AnchorExcerptID string  `json:"anchor_excerpt_id,omitempty"`
	AnchorText      string  `json:"anchor_text,omitempty"`
	AnchorLine      *int    `json:"anchor_line,omitempty"`
	Side            string  `json:"side,omitempty"`
}

var dcTargetFields = map[string][]string{
	"file":     {"kind", "path"},
	"symbol":   {"kind", "path", "name", "receiver"},
	"range":    {"kind", "path", "start_line", "end_line"},
	"scope":    {"kind", "scope_id"},
	"relative": {"kind", "scope_id", "anchor_excerpt_id", "anchor_text", "anchor_line", "side"},
}

func (t DCTarget) MarshalJSON() ([]byte, error) {
	keys, ok := dcTargetFields[t.Kind]
	if !ok {
		return nil, ErrInvalidRunInput
	}
	fields := map[string]any{"kind": t.Kind, "path": t.Path, "name": t.Name, "receiver": t.Receiver, "start_line": t.StartLine, "end_line": t.EndLine, "scope_id": t.ScopeID, "anchor_excerpt_id": t.AnchorExcerptID, "anchor_text": t.AnchorText, "anchor_line": t.AnchorLine, "side": t.Side}
	obj := make(map[string]any, len(keys))
	for _, k := range keys {
		obj[k] = fields[k]
	}
	return json.Marshal(obj)
}

// ValidateDirectedValue checks original string bytes and bounded DTO shape before encoding.
func ValidateDirectedValue(value any) error {
	return dcValidate(reflect.ValueOf(value), reflect.StructTag(""))
}
func dcValidate(v reflect.Value, tag reflect.StructTag) error { return dcValidateDepth(v, tag, 0) }
func dcValidateDepth(v reflect.Value, tag reflect.StructTag, depth int) error {
	if depth > 128 {
		return ErrInvalidRunInput
	}
	if !v.IsValid() {
		return nil
	}
	if v.Kind() == reflect.Pointer || v.Kind() == reflect.Interface {
		if v.IsNil() {
			return nil
		}
		return dcValidateDepth(v.Elem(), tag, depth+1)
	}
	if v.Type() == reflect.TypeOf(json.Number("")) {
		if _, err := strconv.ParseInt(v.Interface().(json.Number).String(), 10, 64); err != nil || v.Interface().(json.Number).String() == "-0" {
			return ErrInvalidRunInput
		}
	}
	n := -1
	switch v.Kind() {
	case reflect.String:
		if !utf8.ValidString(v.String()) {
			return ErrInvalidRunInput
		}
		n = len(v.String())
		if e := tag.Get("dcenum"); e != "" {
			found := false
			for _, s := range strings.Split(e, "|") {
				found = found || s == v.String()
			}
			if !found {
				return ErrInvalidRunInput
			}
		}
		if p := tag.Get("dcpattern"); p != "" {
			ok, err := regexp.MatchString(p, v.String())
			if err != nil || !ok {
				return ErrInvalidRunInput
			}
		}
	case reflect.Int, reflect.Int64:
		n = int(v.Int())
	case reflect.Slice, reflect.Array:
		if v.Kind() == reflect.Slice && v.IsNil() {
			return ErrInvalidRunInput
		}
		n = v.Len()
		for i := 0; i < v.Len(); i++ {
			if err := dcValidateDepth(v.Index(i), "", depth+1); err != nil {
				return err
			}
		}
	case reflect.Struct:
		if v.Type() == reflect.TypeOf(DCTarget{}) {
			return dcValidateTarget(v.Interface().(DCTarget))
		}
		for i := 0; i < v.NumField(); i++ {
			if err := dcValidateDepth(v.Field(i), v.Type().Field(i).Tag, depth+1); err != nil {
				return err
			}
		}
	case reflect.Map:
		if v.Type().Key().Kind() != reflect.String {
			return ErrInvalidRunInput
		}
		for _, k := range v.MapKeys() {
			if err := dcValidateDepth(k, "", depth+1); err != nil {
				return err
			}
			if err := dcValidateDepth(v.MapIndex(k), "", depth+1); err != nil {
				return err
			}
		}
	case reflect.Bool:
	default:
		return ErrInvalidRunInput
	}
	if n >= 0 {
		if a := tag.Get("dcmin"); a != "" {
			i, _ := strconv.Atoi(a)
			if n < i {
				return ErrInvalidRunInput
			}
		}
		if a := tag.Get("dcmax"); a != "" {
			i, _ := strconv.Atoi(a)
			if n > i {
				return ErrInvalidRunInput
			}
		}
	}
	return nil
}
func dcValidateTarget(t DCTarget) error {
	keys, ok := dcTargetFields[t.Kind]
	if !ok {
		return ErrInvalidRunInput
	}
	allowed := map[string]bool{}
	for _, k := range keys {
		allowed[k] = true
	}
	v := reflect.ValueOf(t)
	for i := 0; i < v.NumField(); i++ {
		f := v.Type().Field(i)
		key := strings.Split(f.Tag.Get("json"), ",")[0]
		if !allowed[key] && !v.Field(i).IsZero() {
			return ErrInvalidRunInput
		}
	}
	text := func(s string, max int) bool {
		return utf8.ValidString(s) && len(s) > 0 && len(s) <= max && strings.TrimSpace(s) != ""
	}
	id := func(s, p string) bool { ok, _ := regexp.MatchString("^"+p+"[0-9a-f]{64}$", s); return ok }
	if allowed["path"] && !text(t.Path, 512) {
		return ErrInvalidRunInput
	}
	if t.Kind == "symbol" && (!text(t.Name, 128) || (t.Receiver != nil && !text(*t.Receiver, 128))) {
		return ErrInvalidRunInput
	}
	if t.Kind == "range" && (t.StartLine < 1 || t.EndLine < t.StartLine || t.EndLine > 262144) {
		return ErrInvalidRunInput
	}
	if allowed["scope_id"] && !id(t.ScopeID, "dscope_") {
		return ErrInvalidRunInput
	}
	if t.Kind == "relative" && (!id(t.AnchorExcerptID, "dex_") || !text(t.AnchorText, 512) || (t.AnchorLine != nil && (*t.AnchorLine < 1 || *t.AnchorLine > 262144)) || (t.Side != "before" && t.Side != "after")) {
		return ErrInvalidRunInput
	}
	return nil
}

// DirectedCanonical is the C1 codec of this capability only, not a legacy codec.
func DirectedCanonical(value any) ([]byte, error) {
	if err := ValidateDirectedValue(value); err != nil {
		return nil, err
	}
	var b bytes.Buffer
	enc := json.NewEncoder(&b)
	enc.SetEscapeHTML(false)
	if err := enc.Encode(value); err != nil {
		return nil, err
	}
	var tree any
	dec := json.NewDecoder(&b)
	dec.UseNumber()
	if err := dec.Decode(&tree); err != nil {
		return nil, err
	}
	// Re-encoding the generic object orders keys, including those originally in structs.
	var out bytes.Buffer
	enc = json.NewEncoder(&out)
	enc.SetEscapeHTML(false)
	if err := enc.Encode(tree); err != nil {
		return nil, err
	}
	return bytes.TrimSuffix(out.Bytes(), []byte{'\n'}), nil
}
func DirectedHash(value any) (string, error) {
	b, e := DirectedCanonical(value)
	if e != nil {
		return "", e
	}
	return DirectedContentHash(string(b)), nil
}
func DirectedContentHash(text string) string {
	h := sha256.Sum256([]byte(text))
	return hex.EncodeToString(h[:])
}
func DirectedScopeID(source string, s DCScope) (string, error) {
	h, e := DirectedHash(map[string]any{"source_id": source, "kind": s.Kind, "path": s.Path, "content_sha256": s.ContentSHA256, "start_line": s.StartLine, "end_line": s.EndLine, "name": s.Name, "receiver": s.Receiver, "method": s.Method})
	return "dscope_" + h, e
}
func DirectedExcerptID(source string, e DCExcerpt) (string, error) {
	h, err := DirectedHash(map[string]any{"source_id": source, "path": e.Path, "content_sha256": e.ContentSHA256, "start_line": e.StartLine, "end_line": e.EndLine})
	return "dex_" + h, err
}
func DirectedContextID(c DCContext) (string, error) {
	h, e := DirectedHash(map[string]any{"schema_version": c.SchemaVersion, "header": c.Header, "rounds": c.Rounds})
	return "dctx_" + h, e
}
func DirectedRequestHash(h DCHeader, parent *string, op string, i DCIntent, t []DCTarget, b DCBudget) (string, error) {
	return DirectedHash(map[string]any{"header": h, "previous_context_id": parent, "operation": op, "intent": i, "targets": t, "budget": b})
}

// DecodeDirectedRequest performs bounded strict transport admission without a schema dependency.
func DecodeDirectedRequest(data []byte) (InsightDirectedContextRequest, error) {
	var r InsightDirectedContextRequest
	if len(data) > DirectedMaxInputBytes || !utf8.Valid(data) || !dcSurrogatesValid(data) {
		return r, ErrInvalidRunInput
	}
	dec := json.NewDecoder(bytes.NewReader(data))
	dec.UseNumber()
	if err := dcTokens(dec, 0); err != nil {
		return r, ErrInvalidRunInput
	}
	if len(bytes.TrimSpace(data[dec.InputOffset():])) != 0 {
		return r, ErrInvalidRunInput
	}
	if err := dcRawShape(data, reflect.TypeOf(r)); err != nil {
		return r, ErrInvalidRunInput
	}
	if err := json.Unmarshal(data, &r); err != nil {
		return r, ErrInvalidRunInput
	}
	if err := ValidateDirectedValue(r); err != nil {
		return r, err
	}
	return r, nil
}
func dcTokens(d *json.Decoder, depth int) error {
	t, e := d.Token()
	if e != nil {
		return e
	}
	delim, ok := t.(json.Delim)
	if !ok {
		if n, ok := t.(json.Number); ok && strings.ContainsAny(n.String(), ".eE") {
			return ErrInvalidRunInput
		}
		return nil
	}
	if depth >= 64 {
		return ErrInvalidRunInput
	}
	switch delim {
	case '{':
		seen := map[string]bool{}
		for d.More() {
			k, e := d.Token()
			if e != nil {
				return e
			}
			s, ok := k.(string)
			if !ok || seen[s] {
				return ErrInvalidRunInput
			}
			seen[s] = true
			if e = dcTokens(d, depth+1); e != nil {
				return e
			}
		}
	case '[':
		for d.More() {
			if e = dcTokens(d, depth+1); e != nil {
				return e
			}
		}
	default:
		return ErrInvalidRunInput
	}
	_, e = d.Token()
	return e
}
func dcSurrogatesValid(b []byte) bool {
	in := false
	for i := 0; i < len(b); i++ {
		if b[i] == '"' {
			in = !in
			continue
		}
		if !in || b[i] != '\\' {
			continue
		}
		i++
		if i >= len(b) {
			return false
		}
		if b[i] != 'u' {
			continue
		}
		if i+4 >= len(b) {
			return false
		}
		n, e := strconv.ParseUint(string(b[i+1:i+5]), 16, 16)
		if e != nil {
			return false
		}
		i += 4
		if n >= 0xDC00 && n <= 0xDFFF {
			return false
		}
		if n >= 0xD800 && n <= 0xDBFF {
			if i+6 >= len(b) || b[i+1] != '\\' || b[i+2] != 'u' {
				return false
			}
			lo, e := strconv.ParseUint(string(b[i+3:i+7]), 16, 16)
			if e != nil || lo < 0xDC00 || lo > 0xDFFF {
				return false
			}
			i += 6
		}
	}
	return !in
}
func dcRawShape(data []byte, t reflect.Type) error {
	if t.Kind() == reflect.Pointer {
		if bytes.Equal(bytes.TrimSpace(data), []byte("null")) {
			return nil
		}
		return dcRawShape(data, t.Elem())
	}
	if bytes.Equal(bytes.TrimSpace(data), []byte("null")) {
		return ErrInvalidRunInput
	}
	if t.Kind() == reflect.Slice {
		var a []json.RawMessage
		if json.Unmarshal(data, &a) != nil {
			return ErrInvalidRunInput
		}
		for _, v := range a {
			if e := dcRawShape(v, t.Elem()); e != nil {
				return e
			}
		}
		return nil
	}
	if t.Kind() != reflect.Struct {
		return nil
	}
	var obj map[string]json.RawMessage
	if json.Unmarshal(data, &obj) != nil {
		return ErrInvalidRunInput
	}
	fields := map[string]reflect.Type{}
	for i := 0; i < t.NumField(); i++ {
		f := t.Field(i)
		fields[strings.Split(f.Tag.Get("json"), ",")[0]] = f.Type
	}
	if t == reflect.TypeOf(DCTarget{}) {
		var kind string
		if json.Unmarshal(obj["kind"], &kind) != nil {
			return ErrInvalidRunInput
		}
		keys, ok := dcTargetFields[kind]
		if !ok {
			return ErrInvalidRunInput
		}
		selected := map[string]reflect.Type{}
		for _, k := range keys {
			selected[k] = fields[k]
		}
		fields = selected
	}
	if len(fields) != len(obj) {
		return ErrInvalidRunInput
	}
	for k, ft := range fields {
		v, ok := obj[k]
		if !ok {
			return ErrInvalidRunInput
		}
		if e := dcRawShape(v, ft); e != nil {
			return e
		}
	}
	return nil
}

// DirectedJSONReport enforces this API's serialized output limit before publication.
func DirectedJSONReport(r InsightDirectedContextReport) ([]byte, error) {
	if err := ValidateDirectedValue(r); err != nil {
		return nil, fmt.Errorf("invalid directed report: %w", err)
	}
	b, e := json.MarshalIndent(r, "", "  ")
	if e != nil {
		return nil, e
	}
	if len(b)+1 > DirectedMaxReportBytes {
		return nil, ErrDirectedContextOutputLimit
	}
	return append(b, '\n'), nil
}
