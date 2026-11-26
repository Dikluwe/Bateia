/**
 * Crystalline Lineage
 * @prompt 00_nucleo/prompts/01_core/usecase/insight_directed_review_test.md
 * @layer L1
 * @updated 2026-11-16
 */
package usecase

import (
	d "bateia/01_core/domain"
	"context"
	"encoding/json"
	"errors"
	"reflect"
	"strings"
	"testing"
)

func rvFixture(t *testing.T) (d.InsightDirectedReviewRequest, d.InsightDirectedContextReport) {
	t.Helper()
	native := dcFixture("sample.go", "package p // Alpha Beta Gamma\nfunc Alpha() { println(1) }\nfunc Beta() { println(2) }\nfunc Gamma() { println(3) }\n", d.DCTarget{Kind: "range", Path: "sample.go", StartLine: 1, EndLine: 1})
	native.SessionLimits.Rounds = 16
	base := dcCall(t, native)
	raw, _ := json.Marshal(base)
	start := d.ReviewStart{ReviewKey: "local-review", BudgetKey: "shared-budget", Original: d.ReviewOriginal{Kind: "directed-context-report", ID: base.Context.ID, ContentSHA256: d.DirectedContentHash(string(raw)), JSONText: string(raw)}, Context: base.Context, Gaps: []d.ReviewGap{{ID: "a", Version: 1, Claim: "Explain Alpha", Scope: "supplied file", CompletionCondition: "Read Alpha"}, {ID: "b", Version: 1, Claim: "Explain Beta", Scope: "supplied file", CompletionCondition: "Read Beta"}}, Limits: d.ReviewLimits{Calls: 2, AdditionalBytes: 4096, MaxCallBytes: 4096, NewExcerpts: 4, ParseBytes: 65536, ASTNodes: 10000}}
	return d.InsightDirectedReviewRequest{SchemaVersion: d.ReviewRequestVersion, Operation: "start", Source: native.Source, Start: &start}, base
}
func rvCall(t *testing.T, r d.InsightDirectedReviewRequest) d.InsightDirectedReviewReport {
	t.Helper()
	o, e := ApplyInsightDirectedReview(context.Background(), r)
	if e != nil {
		t.Fatal(e)
	}
	if o.SemanticState != "ATTRIBUTED_NOT_VERIFIED" || o.EffectState != "UNVERIFIED" {
		t.Fatal("promotion")
	}
	return o
}
func rvRequest(source d.DCSource, s d.ReviewState, op string) d.InsightDirectedReviewRequest {
	return d.InsightDirectedReviewRequest{SchemaVersion: d.ReviewRequestVersion, Operation: op, Source: source, State: &s}
}
func rvAssess(t *testing.T, source d.DCSource, o d.InsightDirectedReviewReport, gap, decision string) d.InsightDirectedReviewReport {
	t.Helper()
	r := rvRequest(source, o.State, "assess")
	r.Assessment = &d.ReviewAssessment{GapID: gap, GapVersion: 1, ContextID: o.Context.ID, Author: "test investigator", PromptVersion: d.ReviewPolicy, Decision: decision, Reason: "The declared criterion needs evaluation.", MissingFact: "The definition is not inspected.", Observation: "The header names this unit.", Interpretation: "A targeted definition may answer the claim.", References: []d.ReviewReference{{Kind: "excerpt", ID: reviewExcerpts(o.Context)[0].ID}}}
	return rvCall(t, r)
}
func rvProposal(o d.InsightDirectedReviewReport, gap, op, symbol string, n int) d.ReviewProposal {
	var a *string
	for _, g := range o.GapViews {
		if g.Gap.ID == gap {
			a = g.AssessmentID
		}
	}
	return d.ReviewProposal{GapID: gap, GapVersion: 1, AssessmentID: *a, ContextID: o.Context.ID, Justification: "Inspect the explicitly named unit mentioned in delivered context.", Operation: op, Intent: d.DCIntent{Question: o.Context.Header.RootQuestion, FocusQuestion: "Read only the requested definition.", Gap: "Its body has not been delivered.", CompletionCondition: "Deliver the definition or list omissions."}, Targets: []d.DCTarget{{Kind: "symbol", Path: "sample.go", Name: symbol}}, Budget: d.DCBudget{AdditionalBytes: n, NewExcerpts: 4, ParseBytes: 65536, ASTNodes: 10000}}
}
func rvPrepare(t *testing.T, source d.DCSource, o d.InsightDirectedReviewReport, p d.ReviewProposal) d.InsightDirectedReviewReport {
	r := rvRequest(source, o.State, "prepare")
	r.Proposal = &p
	return rvCall(t, r)
}
func rvDispatch(t *testing.T, source d.DCSource, o d.InsightDirectedReviewReport) d.InsightDirectedReviewReport {
	t.Helper()
	id := o.Pending.CallID
	r := rvRequest(source, o.State, "dispatch")
	r.CallID = &id
	return rvCall(t, r)
}
func rvExecute(t *testing.T, source d.DCSource, o d.InsightDirectedReviewReport) d.InsightDirectedReviewReport {
	t.Helper()
	id := o.Pending.CallID
	r := rvRequest(source, o.State, "execute")
	r.CallID = &id
	return rvCall(t, r)
}
func TestReviewSharedBudgetCurrentContextAndCalls(t *testing.T) {
	input, base := rvFixture(t)
	source := input.Source
	first := rvCall(t, input)
	if first.NextAction != "ASSESS" || first.Usage.CallsUsed != 0 {
		t.Fatal(first.NextAction)
	}
	a := rvAssess(t, source, first, "a", "NEED_SCOPE_EXTENSION")
	p := rvProposal(a, "a", "extend", "Alpha", 64)
	prepared := rvPrepare(t, source, a, p)
	if prepared.Usage.CallsUsed != 0 || prepared.Usage.ReservedPayload != 64 {
		t.Fatal(prepared.Usage)
	}
	dispatched := rvDispatch(t, source, prepared)
	if dispatched.Usage.CallsUsed != 1 {
		t.Fatal("dispatch not charged")
	}
	done := rvExecute(t, source, dispatched)
	if done.Usage.PayloadUsed != len("func Alpha() { println(1) }\n") || done.Usage.ReservedPayload != 0 || !reflect.DeepEqual(done.Context.Rounds[:1], base.Context.Rounds) {
		t.Fatal("debit/prefix", done.Usage)
	}
	// Another gap does not reset budget. Its old context is rejected.
	b := rvAssess(t, source, done, "b", "NEED_SCOPE_EXTENSION")
	p2 := rvProposal(b, "b", "extend", "Beta", 64)
	r := rvRequest(source, b.State, "prepare")
	stale := p2
	stale.ContextID = base.Context.ID
	r.Proposal = &stale
	if _, e := ApplyInsightDirectedReview(context.Background(), r); !errors.Is(e, d.ErrIntegrity) {
		t.Fatal("stale proposal", e)
	}
	done2 := rvExecute(t, source, rvDispatch(t, source, rvPrepare(t, source, b, p2)))
	if done2.Usage.CallsUsed != 2 || done2.Usage.PayloadUsed != len("func Alpha() { println(1) }\n")+len("func Beta() { println(2) }\n") {
		t.Fatal(done2.Usage)
	}
	again := rvAssess(t, source, done2, "a", "NEED_SCOPE_EXTENSION")
	blocked := rvPrepare(t, source, again, rvProposal(again, "a", "extend", "Gamma", 64))
	if blocked.NextAction != "STOP" || blocked.Usage.CallsUsed != 2 || blocked.LastResult.Context.ID != done2.Context.ID {
		t.Fatal("third call allowed")
	}
}
func TestReviewZeroPayloadLocatorAndChangedRead(t *testing.T) {
	input, _ := rvFixture(t)
	source := input.Source
	o := rvAssess(t, source, rvCall(t, input), "a", "NEED_SCOPE_EXTENSION")
	zero := rvExecute(t, source, rvDispatch(t, source, rvPrepare(t, source, o, rvProposal(o, "a", "extend", "Alpha", 1))))
	if zero.Usage.CallsUsed != 1 || zero.Usage.PayloadUsed != 0 || zero.LastResult.Costs.NewScopes != 1 {
		t.Fatal("zero accounting")
	}
	a := rvAssess(t, source, zero, "a", "NEED_CONTEXT")
	p := rvProposal(a, "a", "read", "Alpha", 4096)
	p.Targets = []d.DCTarget{{Kind: "scope", ScopeID: *zero.LastResult.TargetResults[0].ScopeID}}
	read := rvExecute(t, source, rvDispatch(t, source, rvPrepare(t, source, a, p)))
	if read.Usage.CallsUsed != 2 || read.Usage.PayloadUsed != len("func Alpha() { println(1) }\n") || len(read.Context.Rounds) != 3 {
		t.Fatal(read.Usage)
	}
	if !reflect.DeepEqual(read.State.Events[:len(zero.State.Events)], zero.State.Events) {
		t.Fatal("zero event lost")
	}
}

func TestReviewFailureUncertaintyAndReservation(t *testing.T) {
	for _, kind := range []string{"REJECTED", "CANCELED", "UNCERTAIN"} {
		t.Run(kind, func(t *testing.T) {
			r, _ := rvFixture(t)
			source := r.Source
			a := rvAssess(t, source, rvCall(t, r), "a", "NEED_SCOPE_EXTENSION")
			prepared := rvPrepare(t, source, a, rvProposal(a, "a", "extend", "Alpha", 64))
			sent := rvDispatch(t, source, prepared)
			q := rvRequest(source, sent.State, "fail")
			id := sent.Pending.CallID
			q.CallID = &id
			q.Failure = &d.ReviewFailure{Kind: kind, Reason: "Declared executor outcome"}
			failed := rvCall(t, q)
			if failed.NextAction != "CLOSED" || failed.Usage.CallsUsed != 1 || !reflect.DeepEqual(failed.Context, sent.Context) {
				t.Fatal("failure lost budget/context")
			}
			if (failed.Usage.ReservedPayload == 64) != (kind == "UNCERTAIN") {
				t.Fatal("uncertain credit", failed.Usage)
			}
			q.State = &failed.State
			duplicate := rvCall(t, q)
			if duplicate.State.ID != failed.State.ID {
				t.Fatal("duplicate failure charged")
			}
			q.Failure = &d.ReviewFailure{Kind: kind, Reason: "Conflicting receipt"}
			if _, e := ApplyInsightDirectedReview(context.Background(), q); !errors.Is(e, d.ErrIntegrity) {
				t.Fatal("divergent failure accepted", e)
			}
		})
	}
}
func TestReviewDispatchAndAcceptanceIdempotent(t *testing.T) {
	r, _ := rvFixture(t)
	source := r.Source
	a := rvAssess(t, source, rvCall(t, r), "a", "NEED_SCOPE_EXTENSION")
	prepared := rvPrepare(t, source, a, rvProposal(a, "a", "extend", "Alpha", 64))
	sent := rvDispatch(t, source, prepared)
	again := rvDispatch(t, source, sent)
	if again.State.ID != sent.State.ID || again.Usage.CallsUsed != 1 {
		t.Fatal("dispatch duplicate")
	}
	native, e := DeepenInsightContext(context.Background(), sent.Pending.Request)
	if e != nil {
		t.Fatal(e)
	}
	q := rvRequest(source, sent.State, "accept")
	id := sent.Pending.CallID
	q.CallID = &id
	q.Result = &native
	accepted := rvCall(t, q)
	q.State = &accepted.State
	duplicate := rvCall(t, q)
	if duplicate.State.ID != accepted.State.ID || duplicate.Usage != accepted.Usage {
		t.Fatal("duplicate acceptance")
	}
	q.Result.Costs.NewExcerptBytes++
	if _, e = ApplyInsightDirectedReview(context.Background(), q); !errors.Is(e, d.ErrIntegrity) {
		t.Fatal("conflicting receipt", e)
	}
	exec := rvRequest(source, accepted.State, "execute")
	exec.CallID = &id
	repeated := rvCall(t, exec)
	if repeated.State.ID != accepted.State.ID {
		t.Fatal("reexecution")
	}
}
func TestReviewReferencesSufficiencyRevisionsAndStop(t *testing.T) {
	r, _ := rvFixture(t)
	source := r.Source
	o := rvCall(t, r)
	sufficient := rvAssess(t, source, o, "a", "SUFFICIENT_LOCAL_GAP")
	if sufficient.Usage.CallsUsed != 0 || sufficient.GapViews[0].Assessment.Decision != "SUFFICIENT_LOCAL_GAP" {
		t.Fatal("sufficiency spent budget")
	}
	// A valid citation is only attributed, even when an external investigator gives an irrelevant interpretation.
	if sufficient.SemanticState != "ATTRIBUTED_NOT_VERIFIED" {
		t.Fatal("opinion promoted")
	}
	q := rvRequest(source, sufficient.State, "gap")
	g := sufficient.GapViews[0].Gap
	g.Version = 2
	g.Claim = "Corrected claim"
	q.Gap = &g
	revised := rvCall(t, q)
	if revised.GapViews[0].Assessment != nil || sufficient.GapViews[0].Gap.Version != 1 {
		t.Fatal("old claim overwritten")
	}
	q = rvRequest(source, o.State, "assess")
	q.Assessment = &d.ReviewAssessment{GapID: "a", GapVersion: 1, ContextID: o.Context.ID, Author: "A", PromptVersion: "test", Decision: "SUFFICIENT_LOCAL_GAP", Reason: "Only metadata", References: []d.ReviewReference{{Kind: "scope", ID: reviewScopes(o.Context)[0].ID}}}
	if _, e := ApplyInsightDirectedReview(context.Background(), q); !errors.Is(e, d.ErrInvalidRunInput) {
		t.Fatal("scope body inferred", e)
	}
	q.Assessment.References = []d.ReviewReference{{Kind: "excerpt", ID: "dex_" + strings.Repeat("0", 64)}}
	if _, e := ApplyInsightDirectedReview(context.Background(), q); !errors.Is(e, d.ErrIntegrity) {
		t.Fatal("false reference", e)
	}
	external := rvAssess(t, source, o, "a", "NEED_EXPERIMENT")
	external = rvAssess(t, source, external, "b", "NEED_SOURCE")
	if external.NextAction != "STOP" || *external.StopReason != "EXTERNAL_ACTION_REQUIRED" {
		t.Fatal(external.NextAction)
	}
	q = rvRequest(source, external.State, "stop")
	reason := "Needs different evidence"
	q.StopReason = &reason
	closed := rvCall(t, q)
	if closed.NextAction != "CLOSED" || closed.Usage.CallsUsed != 0 {
		t.Fatal("stop")
	}
}
func TestReviewTamperingInvalidShapesAndNoMutation(t *testing.T) {
	r, _ := rvFixture(t)
	original, _ := json.Marshal(r)
	o := rvCall(t, r)
	after, _ := json.Marshal(r)
	if string(original) != string(after) {
		t.Fatal("caller mutated")
	}
	q := rvRequest(r.Source, o.State, "assess")
	q.Gap = &d.ReviewGap{}
	if _, e := ApplyInsightDirectedReview(context.Background(), q); !errors.Is(e, d.ErrInvalidRunInput) {
		t.Fatal("bad action payload", e)
	}
	s := o.State
	s.Header.BudgetKey = "reset"
	q = rvRequest(r.Source, s, "stop")
	reason := "done"
	q.StopReason = &reason
	if _, e := ApplyInsightDirectedReview(context.Background(), q); !errors.Is(e, d.ErrIntegrity) {
		t.Fatal("seal accepted", e)
	}
	ctx, cancel := context.WithCancel(context.Background())
	cancel()
	if _, e := ApplyInsightDirectedReview(ctx, r); !errors.Is(e, context.Canceled) {
		t.Fatal(e)
	}
	// Deep-copy output cannot mutate an earlier result/input.
	o.State.Header.BaseContext.Rounds[0].ExcerptsAdded[0].Text = "changed"
	if r.Start.Context.Rounds[0].ExcerptsAdded[0].Text == "changed" {
		t.Fatal("alias")
	}
}
func TestReviewSharedPayloadNotResetByOtherGap(t *testing.T) {
	r, _ := rvFixture(t)
	r.Start.Limits.AdditionalBytes = 40
	r.Start.Limits.MaxCallBytes = 40
	source := r.Source
	o := rvAssess(t, source, rvCall(t, r), "a", "NEED_SCOPE_EXTENSION")
	one := rvExecute(t, source, rvDispatch(t, source, rvPrepare(t, source, o, rvProposal(o, "a", "extend", "Alpha", 30))))
	second := rvAssess(t, source, one, "b", "NEED_SCOPE_EXTENSION")
	q := rvRequest(source, second.State, "prepare")
	p := rvProposal(second, "b", "extend", "Beta", 30)
	q.Proposal = &p
	if _, e := ApplyInsightDirectedReview(context.Background(), q); !errors.Is(e, d.ErrDirectedReviewTransition) {
		t.Fatal("gap reset shared bytes", e)
	}
	if second.Usage.PayloadUsed != len("func Alpha() { println(1) }\n") || second.Usage.CallsUsed != 1 {
		t.Fatal(second.Usage)
	}
}
func TestReviewPreparedAbandonAndDispatchRequired(t *testing.T) {
	r, _ := rvFixture(t)
	source := r.Source
	o := rvAssess(t, source, rvCall(t, r), "a", "NEED_SCOPE_EXTENSION")
	prepared := rvPrepare(t, source, o, rvProposal(o, "a", "extend", "Alpha", 64))
	id := prepared.Pending.CallID
	q := rvRequest(source, prepared.State, "execute")
	q.CallID = &id
	if _, e := ApplyInsightDirectedReview(context.Background(), q); !errors.Is(e, d.ErrDirectedReviewTransition) {
		t.Fatal("execute before recorded dispatch", e)
	}
	q.Operation = "abandon"
	abandoned := rvCall(t, q)
	if abandoned.Usage.CallsUsed != 0 || abandoned.Usage.ReservedPayload != 0 || abandoned.Pending != nil {
		t.Fatal("abandon charged")
	}
}

func TestReviewUnknownSourceAndIdenticalZeroRetryRejected(t *testing.T) {
	r, _ := rvFixture(t)
	source := r.Source
	a := rvAssess(t, source, rvCall(t, r), "a", "NEED_SCOPE_EXTENSION")
	p := rvProposal(a, "a", "extend", "Alpha", 1)
	q := rvRequest(source, a.State, "prepare")
	outside := p
	outside.Targets = []d.DCTarget{{Kind: "file", Path: "not-supplied.go"}}
	q.Proposal = &outside
	if _, e := ApplyInsightDirectedReview(context.Background(), q); !errors.Is(e, d.ErrInvalidRunInput) {
		t.Fatal("source acquisition fallback", e)
	}
	zero := rvExecute(t, source, rvDispatch(t, source, rvPrepare(t, source, a, p)))
	updated := rvAssess(t, source, zero, "a", "NEED_SCOPE_EXTENSION")
	q = rvRequest(source, updated.State, "prepare")
	repeat := rvProposal(updated, "a", "extend", "Alpha", 1)
	q.Proposal = &repeat
	if _, e := ApplyInsightDirectedReview(context.Background(), q); !errors.Is(e, d.ErrDirectedReviewTransition) {
		t.Fatal("identical zero-progress retry", e)
	}
}
func TestReviewInheritedSessionAndResultBinding(t *testing.T) {
	r, _ := rvFixture(t)
	source := r.Source
	o := rvAssess(t, source, rvCall(t, r), "a", "NEED_SCOPE_EXTENSION")
	prepared := rvPrepare(t, source, o, rvProposal(o, "a", "extend", "Alpha", 64))
	sent := rvDispatch(t, source, prepared)
	native, e := DeepenInsightContext(context.Background(), sent.Pending.Request)
	if e != nil {
		t.Fatal(e)
	}
	native.Costs.NewExcerptBytes++
	q := rvRequest(source, sent.State, "accept")
	id := sent.Pending.CallID
	q.CallID = &id
	q.Result = &native
	if _, e = ApplyInsightDirectedReview(context.Background(), q); !errors.Is(e, d.ErrIntegrity) {
		t.Fatal("false debit", e)
	}
	if sent.Usage.CallsUsed != 1 || sent.Usage.ReservedPayload != 64 {
		t.Fatal("error mutated caller")
	}
	altered := source
	altered.Files = append([]d.DCFile{}, source.Files...)
	altered.Files[0].Content += "// drift\n"
	altered.Files[0].ContentSHA256 = d.DirectedContentHash(altered.Files[0].Content)
	q.Source = altered
	if _, e = ApplyInsightDirectedReview(context.Background(), q); !errors.Is(e, d.ErrIntegrity) {
		t.Fatal("source drift", e)
	}
}
func TestReviewExplorationOriginalAndTypedCardReferences(t *testing.T) {
	r, base := rvFixture(t)
	source := r.Source
	x := base.Context.Rounds[0].ExcerptsAdded[0]
	card := d.InsightReadingCard{ID: "card_" + strings.Repeat("0", 64), Source: d.ImmutableCandidateRef{Repository: "example/sample", Commit: source.Repository.Commit}, Reference: d.LocatedInsightReference{InsightObservationReference: d.InsightObservationReference{Path: x.Path, StartLine: x.StartLine, EndLine: x.EndLine, ContentHash: "sha256:" + x.ContentSHA256}, Excerpt: strings.TrimSuffix(x.Text, "\n")}}
	legacy := d.InsightExplorationReport{SchemaVersion: "insight-exploration-v1", ID: "exploration_" + strings.Repeat("1", 64), Question: base.Context.Header.RootQuestion, Cards: []d.InsightReadingCard{card}}
	raw, _ := json.Marshal(legacy)
	r.Start.Original = d.ReviewOriginal{Kind: "exploration-report", ID: legacy.ID, ContentSHA256: d.DirectedContentHash(string(raw)), JSONText: string(raw)}
	o := rvCall(t, r)
	q := rvRequest(source, o.State, "assess")
	q.Assessment = &d.ReviewAssessment{GapID: "a", GapVersion: 1, ContextID: o.Context.ID, Author: "agent", PromptVersion: "v1", Decision: "SUFFICIENT_LOCAL_GAP", Reason: "Declared support", References: []d.ReviewReference{{Kind: "card", ID: card.ID}}}
	accepted := rvCall(t, q)
	if accepted.State.Header.Original.JSONText != string(raw) {
		t.Fatal("original artifact rewritten")
	}
	q.Assessment.References[0].Kind = "excerpt"
	if _, e := ApplyInsightDirectedReview(context.Background(), q); !errors.Is(e, d.ErrIntegrity) {
		t.Fatal("namespace conversion", e)
	}
}
func TestReviewBoundsAndRootBinding(t *testing.T) {
	for _, n := range []int{-1, 0, 8, 9} {
		r, _ := rvFixture(t)
		r.Start.Limits.Calls = n
		_, e := ApplyInsightDirectedReview(context.Background(), r)
		if n == 8 && e != nil || n != 8 && !errors.Is(e, d.ErrInvalidRunInput) {
			t.Fatal(n, e)
		}
	}
	r, _ := rvFixture(t)
	source := r.Source
	a := rvAssess(t, source, rvCall(t, r), "a", "NEED_SCOPE_EXTENSION")
	s := a.State
	s.Header.ReviewKey = "other-review"
	s.ID, _ = d.ReviewStateID(s)
	q := rvRequest(source, s, "stop")
	reason := "done"
	q.StopReason = &reason
	if _, e := ApplyInsightDirectedReview(context.Background(), q); !errors.Is(e, d.ErrIntegrity) {
		t.Fatal("events spliced across review roots", e)
	}
}

func TestReviewActualExecutionFailureKeepsDispatchedDebit(t *testing.T) {
	r, _ := rvFixture(t)
	source := r.Source
	a := rvAssess(t, source, rvCall(t, r), "a", "NEED_SCOPE_EXTENSION")
	one := rvExecute(t, source, rvDispatch(t, source, rvPrepare(t, source, a, rvProposal(a, "a", "extend", "Alpha", 64))))
	b := rvAssess(t, source, one, "b", "NEED_SCOPE_EXTENSION")
	p := rvProposal(b, "b", "extend", "Beta", 64)
	p.Budget.ParseBytes = 1
	failed := rvExecute(t, source, rvDispatch(t, source, rvPrepare(t, source, b, p)))
	if failed.NextAction != "CLOSED" || *failed.StopReason != "REJECTED" || failed.Usage.CallsUsed != 2 || failed.Context.ID != one.Context.ID || failed.Usage.PayloadUsed != one.Usage.PayloadUsed {
		t.Fatal("execution failure refunded or admitted evidence", failed.Usage)
	}
}
func TestReviewDuplicateDispatchAfterSettlement(t *testing.T) {
	r, _ := rvFixture(t)
	source := r.Source
	a := rvAssess(t, source, rvCall(t, r), "a", "NEED_SCOPE_EXTENSION")
	sent := rvDispatch(t, source, rvPrepare(t, source, a, rvProposal(a, "a", "extend", "Alpha", 64)))
	id := sent.Pending.CallID
	done := rvExecute(t, source, sent)
	q := rvRequest(source, done.State, "dispatch")
	q.CallID = &id
	again := rvCall(t, q)
	if again.State.ID != done.State.ID || again.Usage != done.Usage {
		t.Fatal("settled duplicate")
	}
}
