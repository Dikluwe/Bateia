/**
 * Crystalline Lineage
 * @prompt 00_nucleo/prompts/01_core/domain/insight_directed_review_test.md
 * @layer L1
 * @updated 2026-11-16
 */
package domain

import (
	"encoding/json"
	"errors"
	"strings"
	"testing"
)

func TestReviewTransportStrictAndBounded(t *testing.T) {
	// A structurally complete stop request; semantic state admission belongs to usecase.
	q := InsightDirectedReviewRequest{SchemaVersion: ReviewRequestVersion, Operation: "stop", Source: DCSource{Repository: DCRepository{Owner: "a", Repo: "b", Commit: strings.Repeat("a", 40)}, Files: []DCFile{{Path: "a.txt", Content: "x", ContentSHA256: DirectedContentHash("x")}}}}
	reason := "done"
	q.StopReason = &reason
	raw, _ := json.Marshal(q)
	if _, e := DecodeDirectedReviewRequest(raw); e != nil {
		t.Fatal(e)
	}
	cases := []string{strings.Replace(string(raw), `"state":null,`, "", 1), strings.Replace(string(raw), `"state":null`, `"state":null,"state":null`, 1), strings.Replace(string(raw), `"state":null`, `"state":null,"extra":0`, 1), strings.Replace(string(raw), `"stop_reason":"done"`, `"stop_reason":"\ud800"`, 1), string(raw) + `{}`, strings.Repeat(" ", ReviewMaxInputBytes) + string(raw)}
	for i, s := range cases {
		if _, e := DecodeDirectedReviewRequest([]byte(s)); e == nil {
			t.Fatal("invalid transport", i)
		}
	}
	if e := ValidateReviewValue(ReviewLimits{Calls: -1, AdditionalBytes: 4096, MaxCallBytes: 4096, NewExcerpts: 4, ParseBytes: 65536, ASTNodes: 10000}); !errors.Is(e, ErrInvalidRunInput) {
		t.Fatal("negative limit admitted", e)
	}
}
func TestReviewIdentityLiteralC1AndNulls(t *testing.T) {
	event := ReviewEvent{RootID: "drv_" + strings.Repeat("0", 64), Index: 1, Kind: "STOP", StopReason: reviewString("done")}
	id, e := ReviewEventID(event)
	if e != nil {
		t.Fatal(e)
	}
	literal := `{"assessment":null,"call_id":null,"failure":null,"gap":null,"index":1,"kind":"STOP","parent_id":null,"proposal":null,"result":null,"root_id":"drv_0000000000000000000000000000000000000000000000000000000000000000","stop_reason":"done"}`
	if id != "drve_"+DirectedContentHash(literal) {
		t.Fatal("event preimage changed")
	}
	event.ID = id
	withID, e := ReviewEventID(event)
	if e != nil || withID != id {
		t.Fatal("self identity included")
	}
	event.StopReason = reviewString("different")
	other, _ := ReviewEventID(event)
	if other == id {
		t.Fatal("event ignores payload")
	}
	encoded, _ := json.Marshal(InsightDirectedReviewRequest{})
	if !strings.Contains(string(encoded), `"failure":null`) {
		t.Fatal("lost null")
	}
}
func reviewString(s string) *string { return &s }

func TestReviewEarlyStructuralAndAggregateBounds(t *testing.T) {
	if e := ValidateReviewValue(ReviewState{Events: make([]ReviewEvent, 65)}); !errors.Is(e, ErrInvalidRunInput) {
		t.Fatal("event bound", e)
	}
	if e := ValidateReviewValue(map[string]string{"payload": strings.Repeat("x", (4<<20)+1)}); !errors.Is(e, ErrDirectedReviewLimit) {
		t.Fatal("original aggregate bound", e)
	}
}
