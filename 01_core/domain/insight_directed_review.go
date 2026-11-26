/**
 * Crystalline Lineage
 * @prompt 00_nucleo/prompts/01_core/domain/insight_directed_review.md
 * @layer L1
 * @updated 2026-11-16
 */
package domain

import (
	"bytes"
	"encoding/json"
	"errors"
	"reflect"
	"strconv"
	"unicode/utf8"
)

const (
	ReviewRequestVersion = "insight-directed-review-request-v1"
	ReviewStateVersion   = "insight-directed-review-state-v1"
	ReviewReportVersion  = "insight-directed-review-report-v1"
	ReviewPolicy         = "directed-review-agent-v1"
	ReviewMaxInputBytes  = 8 << 20
	ReviewMaxStateBytes  = 2 << 20
	ReviewMaxOutputBytes = 8 << 20
)

var ErrDirectedReviewTransition = errors.New("invalid directed review transition")
var ErrDirectedReviewLimit = errors.New("directed review storage limit")

type ReviewOriginal struct {
	Kind          string `json:"kind" dcenum:"directed-context-report|exploration-report"`
	ID            string `json:"id" dcmin:"1" dcmax:"128"`
	ContentSHA256 string `json:"content_sha256" dcpattern:"^[0-9a-f]{64}$"`
	JSONText      string `json:"json_text" dcmin:"1" dcmax:"262144"`
}
type ReviewLimits struct {
	Calls           int `json:"calls" dcmin:"1" dcmax:"8"`
	AdditionalBytes int `json:"additional_bytes" dcmin:"1" dcmax:"65536"`
	MaxCallBytes    int `json:"max_call_bytes" dcmin:"1" dcmax:"32768"`
	NewExcerpts     int `json:"new_excerpts" dcmin:"1" dcmax:"16"`
	ParseBytes      int `json:"parse_bytes" dcmin:"1" dcmax:"1048576"`
	ASTNodes        int `json:"ast_nodes" dcmin:"1" dcmax:"100000"`
}
type ReviewGap struct {
	ID                  string `json:"id" dcmin:"1" dcmax:"120"`
	Version             int    `json:"version" dcmin:"1" dcmax:"32"`
	Claim               string `json:"claim" dcmin:"1" dcmax:"1500"`
	Scope               string `json:"scope" dcmin:"1" dcmax:"1000"`
	CompletionCondition string `json:"completion_condition" dcmin:"1" dcmax:"1500"`
}
type ReviewReference struct {
	Kind string `json:"kind" dcenum:"excerpt|scope|card"`
	ID   string `json:"id" dcmin:"1" dcmax:"128"`
}
type ReviewAssessment struct {
	GapID          string            `json:"gap_id" dcmin:"1" dcmax:"120"`
	GapVersion     int               `json:"gap_version" dcmin:"1" dcmax:"32"`
	ContextID      string            `json:"context_id" dcpattern:"^dctx_[0-9a-f]{64}$"`
	Author         string            `json:"author" dcmin:"1" dcmax:"120"`
	PromptVersion  string            `json:"prompt_version" dcmin:"1" dcmax:"120"`
	Decision       string            `json:"decision" dcenum:"SUFFICIENT_LOCAL_GAP|NEED_CONTEXT|NEED_SCOPE_EXTENSION|NEED_SOURCE|NEED_EXPERIMENT|STOP_INCOMPLETE"`
	Reason         string            `json:"reason" dcmin:"1" dcmax:"1500"`
	MissingFact    string            `json:"missing_fact" dcmin:"0" dcmax:"1500"`
	Observation    string            `json:"observation" dcmin:"0" dcmax:"1500"`
	Interpretation string            `json:"interpretation" dcmin:"0" dcmax:"1500"`
	References     []ReviewReference `json:"references" dcmin:"0" dcmax:"32"`
}
type ReviewProposal struct {
	GapID         string     `json:"gap_id" dcmin:"1" dcmax:"120"`
	GapVersion    int        `json:"gap_version" dcmin:"1" dcmax:"32"`
	AssessmentID  string     `json:"assessment_id" dcpattern:"^drve_[0-9a-f]{64}$"`
	ContextID     string     `json:"context_id" dcpattern:"^dctx_[0-9a-f]{64}$"`
	Justification string     `json:"justification" dcmin:"1" dcmax:"1500"`
	Operation     string     `json:"operation" dcenum:"read|extend"`
	Intent        DCIntent   `json:"intent"`
	Targets       []DCTarget `json:"targets" dcmin:"1" dcmax:"8"`
	Budget        DCBudget   `json:"budget"`
}
type ReviewStart struct {
	ReviewKey string         `json:"review_key" dcmin:"1" dcmax:"120"`
	BudgetKey string         `json:"budget_key" dcmin:"1" dcmax:"120"`
	Original  ReviewOriginal `json:"original"`
	Context   DCContext      `json:"context"`
	Gaps      []ReviewGap    `json:"gaps" dcmin:"1" dcmax:"16"`
	Limits    ReviewLimits   `json:"limits"`
}
type ReviewHeader struct {
	ReviewKey   string         `json:"review_key" dcmin:"1" dcmax:"120"`
	BudgetKey   string         `json:"budget_key" dcmin:"1" dcmax:"120"`
	Original    ReviewOriginal `json:"original"`
	BaseContext DCContext      `json:"base_context"`
	Gaps        []ReviewGap    `json:"gaps" dcmin:"1" dcmax:"16"`
	Limits      ReviewLimits   `json:"limits"`
	PolicyID    string         `json:"policy_id" dcenum:"directed-review-agent-v1"`
}
type ReviewFailure struct {
	Kind   string `json:"kind" dcenum:"REJECTED|CANCELED|UNCERTAIN"`
	Reason string `json:"reason" dcmin:"1" dcmax:"1500"`
}
type ReviewEvent struct {
	RootID     string                        `json:"root_id" dcpattern:"^drv_[0-9a-f]{64}$"`
	ID         string                        `json:"id" dcpattern:"^drve_[0-9a-f]{64}$"`
	Index      int                           `json:"index" dcmin:"1" dcmax:"64"`
	ParentID   *string                       `json:"parent_id" dcpattern:"^drve_[0-9a-f]{64}$"`
	Kind       string                        `json:"kind" dcenum:"GAP|ASSESS|PREPARE|DISPATCH|ACCEPT|FAIL|ABANDON|STOP"`
	Gap        *ReviewGap                    `json:"gap"`
	Assessment *ReviewAssessment             `json:"assessment"`
	Proposal   *ReviewProposal               `json:"proposal"`
	CallID     *string                       `json:"call_id" dcpattern:"^dcall_[0-9a-f]{64}$"`
	Result     *InsightDirectedContextReport `json:"result"`
	Failure    *ReviewFailure                `json:"failure"`
	StopReason *string                       `json:"stop_reason" dcmin:"1" dcmax:"120"`
}
type ReviewState struct {
	SchemaVersion string        `json:"schema_version" dcenum:"insight-directed-review-state-v1"`
	Header        ReviewHeader  `json:"header"`
	Events        []ReviewEvent `json:"events" dcmin:"0" dcmax:"64"`
	ID            string        `json:"id" dcpattern:"^drv_[0-9a-f]{64}$"`
}
type InsightDirectedReviewRequest struct {
	SchemaVersion string                        `json:"schema_version" dcenum:"insight-directed-review-request-v1"`
	Operation     string                        `json:"operation" dcenum:"start|gap|assess|prepare|dispatch|execute|accept|fail|abandon|stop"`
	Source        DCSource                      `json:"source"`
	State         *ReviewState                  `json:"state"`
	Start         *ReviewStart                  `json:"start"`
	Gap           *ReviewGap                    `json:"gap"`
	Assessment    *ReviewAssessment             `json:"assessment"`
	Proposal      *ReviewProposal               `json:"proposal"`
	CallID        *string                       `json:"call_id" dcpattern:"^dcall_[0-9a-f]{64}$"`
	Result        *InsightDirectedContextReport `json:"result"`
	Failure       *ReviewFailure                `json:"failure"`
	StopReason    *string                       `json:"stop_reason" dcmin:"1" dcmax:"120"`
}
type ReviewUsage struct {
	CallsUsed       int `json:"calls_used" dcmin:"0" dcmax:"8"`
	PayloadUsed     int `json:"payload_used" dcmin:"0" dcmax:"65536"`
	ReservedPayload int `json:"reserved_payload" dcmin:"0" dcmax:"32768"`
}
type ReviewGapView struct {
	Gap          ReviewGap         `json:"gap"`
	Assessment   *ReviewAssessment `json:"assessment"`
	AssessmentID *string           `json:"assessment_id" dcpattern:"^drve_[0-9a-f]{64}$"`
}
type ReviewPending struct {
	CallID     string                        `json:"call_id" dcpattern:"^dcall_[0-9a-f]{64}$"`
	ProposalID string                        `json:"proposal_id" dcpattern:"^drve_[0-9a-f]{64}$"`
	Phase      string                        `json:"phase" dcenum:"PREPARED|DISPATCHED|UNCERTAIN"`
	Request    InsightDirectedContextRequest `json:"request"`
}
type InsightDirectedReviewReport struct {
	SchemaVersion      string                        `json:"schema_version" dcenum:"insight-directed-review-report-v1"`
	State              ReviewState                   `json:"state"`
	Context            DCContext                     `json:"context"`
	GapViews           []ReviewGapView               `json:"gap_views" dcmin:"1" dcmax:"16"`
	Usage              ReviewUsage                   `json:"usage"`
	AdmissionCosts     DCCosts                       `json:"admission_costs"`
	Pending            *ReviewPending                `json:"pending"`
	LastResult         *InsightDirectedContextReport `json:"last_result"`
	NextAction         string                        `json:"next_action" dcenum:"ASSESS|PREPARE|DISPATCH|EXECUTE|STOP|CLOSED"`
	StopReason         *string                       `json:"stop_reason" dcmin:"1" dcmax:"120"`
	LimitReasons       []string                      `json:"limit_reasons" dcmin:"0" dcmax:"8"`
	AgentPromptVersion string                        `json:"agent_prompt_version" dcenum:"directed-review-agent-v1"`
	AIInstructions     []string                      `json:"ai_instructions" dcmin:"1" dcmax:"16"`
	SemanticState      string                        `json:"semantic_state" dcenum:"ATTRIBUTED_NOT_VERIFIED"`
	EffectState        string                        `json:"effect_state" dcenum:"UNVERIFIED"`
}

// ReviewCanonical is RV1, a versioned use of C1 for review-only identities.
func ReviewCanonical(value any) ([]byte, error) { return DirectedCanonical(value) }
func ReviewStateID(s ReviewState) (string, error) {
	h, e := DirectedHash(map[string]any{"schema_version": s.SchemaVersion, "header": s.Header, "events": s.Events})
	return "drv_" + h, e
}
func ReviewEventID(e ReviewEvent) (string, error) {
	h, err := DirectedHash(map[string]any{"root_id": e.RootID, "index": e.Index, "parent_id": e.ParentID, "kind": e.Kind, "gap": e.Gap, "assessment": e.Assessment, "proposal": e.Proposal, "call_id": e.CallID, "result": e.Result, "failure": e.Failure, "stop_reason": e.StopReason})
	return "drve_" + h, err
}

// ValidateReviewValue bounds original string aggregates before encoding or cloning.
func ValidateReviewValue(v any) error {
	n := 0
	if !reviewBytes(reflect.ValueOf(v), &n, 0) {
		if n < 0 {
			return ErrInvalidRunInput
		}
		return ErrDirectedReviewLimit
	}
	return ValidateDirectedValue(v)
}
func reviewBytes(v reflect.Value, n *int, depth int) bool {
	if depth > 128 {
		return false
	}
	if !v.IsValid() {
		return true
	}
	switch v.Kind() {
	case reflect.Pointer, reflect.Interface:
		if !v.IsNil() {
			return reviewBytes(v.Elem(), n, depth+1)
		}
	case reflect.Int, reflect.Int64:
		if v.Int() < 0 {
			*n = -1
			return false
		}
	case reflect.String:
		*n += len(v.String())
		if *n > 4<<20 {
			return false
		}
	case reflect.Map:
		for _, key := range v.MapKeys() {
			if !reviewBytes(key, n, depth+1) || !reviewBytes(v.MapIndex(key), n, depth+1) {
				return false
			}
		}
	case reflect.Struct:
		for i := 0; i < v.NumField(); i++ {
			field := v.Field(i)
			if field.Kind() == reflect.Slice {
				if limit := v.Type().Field(i).Tag.Get("dcmax"); limit != "" {
					maximum, err := strconv.Atoi(limit)
					if err != nil || field.Len() > maximum {
						*n = -1
						return false
					}
				}
			}
			if !reviewBytes(v.Field(i), n, depth+1) {
				return false
			}
		}
	case reflect.Slice:
		for i := 0; i < v.Len(); i++ {
			if !reviewBytes(v.Index(i), n, depth+1) {
				return false
			}
		}
	}
	return true
}
func DecodeDirectedReviewRequest(raw []byte) (InsightDirectedReviewRequest, error) {
	var r InsightDirectedReviewRequest
	if len(raw) > ReviewMaxInputBytes || !utf8.Valid(raw) || !dcSurrogatesValid(raw) {
		return r, ErrInvalidRunInput
	}
	dec := json.NewDecoder(bytes.NewReader(raw))
	dec.UseNumber()
	if dcTokens(dec, 0) != nil || len(bytes.TrimSpace(raw[dec.InputOffset():])) != 0 {
		return r, ErrInvalidRunInput
	}
	if dcRawShape(raw, reflect.TypeOf(r)) != nil || json.Unmarshal(raw, &r) != nil {
		return r, ErrInvalidRunInput
	}
	if e := ValidateReviewValue(r); e != nil {
		return r, e
	}
	return r, nil
}
func ReviewJSONReport(r InsightDirectedReviewReport) ([]byte, error) {
	if e := ValidateReviewValue(r); e != nil {
		return nil, e
	}
	b, e := json.MarshalIndent(r, "", "  ")
	if e != nil {
		return nil, e
	}
	if len(b)+1 > ReviewMaxOutputBytes {
		return nil, ErrDirectedReviewLimit
	}
	return append(b, '\n'), nil
}

// ValidateReviewJSON checks the bounded original artifact without normalizing its bytes.
func ValidateReviewJSON(raw []byte, maximum int) error {
	if len(raw) > maximum || !utf8.Valid(raw) || !dcSurrogatesValid(raw) {
		return ErrInvalidRunInput
	}
	dec := json.NewDecoder(bytes.NewReader(raw))
	dec.UseNumber()
	if dcTokens(dec, 0) != nil || len(bytes.TrimSpace(raw[dec.InputOffset():])) != 0 {
		return ErrInvalidRunInput
	}
	return nil
}
