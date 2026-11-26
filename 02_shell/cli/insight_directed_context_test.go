/**
 * Crystalline Lineage
 * @prompt 00_nucleo/prompts/02_shell/cli/insight_directed_context_test.md
 * @layer L2
 * @updated 2026-11-16
 */
package cli

import (
	"bateia/01_core/domain"
	"bytes"
	"encoding/json"
	"errors"
	"io"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

func dcCLIInput(text string) domain.InsightDirectedContextRequest {
	return domain.InsightDirectedContextRequest{SchemaVersion: domain.DirectedRequestVersion, PolicyID: domain.DirectedPolicy, Operation: "start", Intent: domain.DCIntent{Question: "What does this do?", FocusQuestion: "Read definition.", Gap: "Missing definition.", CompletionCondition: "Deliver function."}, Source: domain.DCSource{Repository: domain.DCRepository{Owner: "example", Repo: "sample", Commit: strings.Repeat("a", 40)}, Files: []domain.DCFile{{Path: "a.go", Content: text, ContentSHA256: domain.DirectedContentHash(text)}}}, SessionLimits: domain.DCSessionLimits{TotalBytes: 32768, TotalExcerpts: 64, TotalScopes: 16, Rounds: 8}, Budget: domain.DCBudget{AdditionalBytes: 8192, NewExcerpts: 8, ParseBytes: 1048576, ASTNodes: 50000}, Targets: []domain.DCTarget{{Kind: "symbol", Path: "a.go", Name: "F"}}}
}
func dcSaveCLI(t *testing.T, r domain.InsightDirectedContextRequest) (string, []byte) {
	t.Helper()
	path := filepath.Join(t.TempDir(), "input.json")
	b, e := json.Marshal(r)
	if e != nil {
		t.Fatal(e)
	}
	if e = os.WriteFile(path, b, 0600); e != nil {
		t.Fatal(e)
	}
	return path, b
}
func TestDirectedCLIStdoutAndPublicDispatch(t *testing.T) {
	r := dcCLIInput("package p\nfunc F() {}\n")
	path, before := dcSaveCLI(t, r)
	var out bytes.Buffer
	if e := RunIdeaCommand([]string{"insights", "deepen", "--input", path}, &out); e != nil {
		t.Fatal(e)
	}
	var report domain.InsightDirectedContextReport
	if e := json.Unmarshal(out.Bytes(), &report); e != nil || report.ExecutionState != "COMPLETED" || report.Costs.NewExcerpts != 1 {
		t.Fatal("public dispatch", e, out.String())
	}
	if !bytes.HasSuffix(out.Bytes(), []byte{'\n'}) {
		t.Fatal("missing LF")
	}
	after, _ := os.ReadFile(path)
	if !bytes.Equal(before, after) {
		t.Fatal("input changed")
	}
	r.Budget.AdditionalBytes = 1
	path, _ = dcSaveCLI(t, r)
	out.Reset()
	if e := RunIdeaCommand([]string{"insights", "deepen", "--input=" + path}, &out); e != nil {
		t.Fatal(e)
	}
	_ = json.Unmarshal(out.Bytes(), &report)
	if report.ExecutionState != "PARTIAL" {
		t.Fatal(report.ExecutionState)
	}
	if e := RunIdeaCommand([]string{"insights", "deepen", "--input", path}, dcShortWriter{}); !errors.Is(e, io.ErrShortWrite) {
		t.Fatal(e)
	}
}

type dcShortWriter struct{}

func (dcShortWriter) Write(p []byte) (int, error) { return len(p) - 1, nil }
func TestDirectedCLIRejectsFlagsAndBadTransport(t *testing.T) {
	path, _ := dcSaveCLI(t, dcCLIInput("package p\nfunc F() {}"))
	for _, args := range [][]string{{}, {"--input"}, {"--input", path, "--input", path}, {"--output", path}, {"--input", path, "--output", path}, {"--input", path, "positional"}, {"--unknown", path}} {
		var out bytes.Buffer
		if e := runInsightDirectedContext(args, &out); e == nil || out.Len() != 0 {
			t.Fatal("bad args", args, e)
		}
	}
	data, _ := os.ReadFile(path)
	for _, bad := range [][]byte{append(append([]byte{}, data...), []byte(` {}`)...), []byte(strings.Replace(string(data), `"seed":null`, `"seed":null,"seed":null`, 1)), []byte(strings.Replace(string(data), `"gap":"Missing definition."`, `"gap":"\ud800"`, 1)), bytes.Repeat([]byte{' '}, domain.DirectedMaxInputBytes+1)} {
		if e := os.WriteFile(path, bad, 0600); e != nil {
			t.Fatal(e)
		}
		var out bytes.Buffer
		if e := runInsightDirectedContext([]string{"--input", path}, &out); e == nil || out.Len() != 0 {
			t.Fatal("bad transport admitted", e)
		}
	}
}
func TestDirectedCLISecretsRejectedBeforeWrite(t *testing.T) {
	t.Setenv("GITHUB_TOKEN", "ghp_abcdefghijklmnopqrstuvwxyz0123456789")
	r := dcCLIInput("package p\nfunc F() { _ = \"ghp_abcdefghijklmnopqrstuvwxyz0123456789\" }\n")
	path, _ := dcSaveCLI(t, r)
	var out bytes.Buffer
	if e := runInsightDirectedContext([]string{"--input", path}, &out); e == nil || out.Len() != 0 {
		t.Fatal("secret published", e)
	}
}
