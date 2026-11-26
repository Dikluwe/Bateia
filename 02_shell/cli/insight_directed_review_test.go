/**
 * Crystalline Lineage
 * @prompt 00_nucleo/prompts/02_shell/cli/insight_directed_review_test.md
 * @layer L2
 * @updated 2026-11-16
 */
package cli

import (
	d "bateia/01_core/domain"
	"bateia/01_core/usecase"
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"io"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

func reviewCLIRequest(t *testing.T) d.InsightDirectedReviewRequest {
	t.Helper()
	native := dcCLIInput("package p\nfunc F() {}\n")
	base, e := usecase.DeepenInsightContext(context.Background(), native)
	if e != nil {
		t.Fatal(e)
	}
	raw, _ := json.Marshal(base)
	return d.InsightDirectedReviewRequest{SchemaVersion: d.ReviewRequestVersion, Operation: "start", Source: native.Source, Start: &d.ReviewStart{ReviewKey: "cli-review", BudgetKey: "cli-budget", Original: d.ReviewOriginal{Kind: "directed-context-report", ID: base.Context.ID, ContentSHA256: d.DirectedContentHash(string(raw)), JSONText: string(raw)}, Context: base.Context, Gaps: []d.ReviewGap{{ID: "one", Version: 1, Claim: "Explain F", Scope: "file", CompletionCondition: "Read F"}}, Limits: d.ReviewLimits{Calls: 2, AdditionalBytes: 4096, MaxCallBytes: 4096, NewExcerpts: 4, ParseBytes: 65536, ASTNodes: 10000}}}
}
func TestReviewCLIExplicitPublicModeAndProtection(t *testing.T) {
	req := reviewCLIRequest(t)
	raw, _ := json.Marshal(req)
	path := filepath.Join(t.TempDir(), "input.json")
	if e := os.WriteFile(path, raw, 0600); e != nil {
		t.Fatal(e)
	}
	var out bytes.Buffer
	if e := RunIdeaCommand([]string{"insights", "review", "--input", path}, &out); e != nil {
		t.Fatal(e)
	}
	var report d.InsightDirectedReviewReport
	if e := json.Unmarshal(out.Bytes(), &report); e != nil || report.Usage.CallsUsed != 0 || report.NextAction != "ASSESS" {
		t.Fatal(e, out.String())
	}
	if !bytes.HasSuffix(out.Bytes(), []byte{'\n'}) {
		t.Fatal("LF")
	}
	if saved, _ := os.ReadFile(path); !bytes.Equal(saved, raw) {
		t.Fatal("input changed")
	}
	if e := runInsightDirectedReview([]string{"--input", path}, dcShortWriter{}); !errors.Is(e, io.ErrShortWrite) {
		t.Fatal(e)
	}
	t.Setenv("GITHUB_TOKEN", "configured-secret-171")
	req.Start.ReviewKey = "configured-secret-171"
	secret, _ := json.Marshal(req)
	_ = os.WriteFile(path, secret, 0600)
	out.Reset()
	if e := runInsightDirectedReview([]string{"--input", path}, &out); e == nil || out.Len() != 0 {
		t.Fatal("secret output", e)
	}
}
func TestReviewCLIRejectsFlagsAndMalformedJSON(t *testing.T) {
	for _, args := range [][]string{{}, {"--input"}, {"--input", "a", "--input", "b"}, {"--output", "a"}, {"--input", "a", "--output", "b"}, {"a"}} {
		var b bytes.Buffer
		if e := runInsightDirectedReview(args, &b); e == nil || b.Len() != 0 {
			t.Fatal("flags", args)
		}
	}
	req := reviewCLIRequest(t)
	raw, _ := json.Marshal(req)
	path := filepath.Join(t.TempDir(), "bad.json")
	raw = []byte(strings.Replace(string(raw), `"state":null`, `"state":null,"state":null`, 1))
	_ = os.WriteFile(path, raw, 0600)
	var out bytes.Buffer
	if e := RunIdeaCommand([]string{"insights", "review", "--input", path}, &out); e == nil || out.Len() != 0 {
		t.Fatal("bad JSON")
	}
}
