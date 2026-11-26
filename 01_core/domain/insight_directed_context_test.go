/**
 * Crystalline Lineage
 * @prompt 00_nucleo/prompts/01_core/domain/insight_directed_context_test.md
 * @layer L1
 * @updated 2026-11-16
 */
package domain

import (
	"encoding/json"
	"strings"
	"testing"
)

func TestDirectedC1LiteralVectors(t *testing.T) {
	cases := []struct {
		in   any
		want string
	}{
		{map[string]any{"z": 1, "a": "<>&é"}, `{"a":"<>&é","z":1}`},
		{map[string]any{"x": "\n\t\x01\u2028\u2029"}, `{"x":"\n\t\u0001\u2028\u2029"}`},
		{map[string]any{"b": []int{2, 1}, "a": nil}, `{"a":null,"b":[2,1]}`},
		{map[string]any{"é": "e\u0301", "a": "é"}, "{\"a\":\"é\",\"é\":\"é\"}"},
	}
	for _, c := range cases {
		b, e := DirectedCanonical(c.in)
		if e != nil || string(b) != c.want {
			t.Fatalf("C1 %q: %v, want %q", b, e, c.want)
		}
	}
	for _, v := range []any{map[string]any{"x": 1.5}, map[string]any{"x": json.Number("1.0")}, map[string]any{"x": string([]byte{0xff})}} {
		if _, e := DirectedCanonical(v); e == nil {
			t.Fatal("unrepresentable value admitted")
		}
	}
	if _, e := DirectedCanonical(map[string]any{"x": "�"}); e != nil {
		t.Fatal(e)
	}
	if DirectedContentHash("abc") != "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad" {
		t.Fatal("SHA256 vector")
	}
}

func directedTransportFixture() string {
	return `{"schema_version":"insight-directed-request-v1","policy_id":"offline-go-whole-gaps-v1","operation":"start","intent":{"question":"Why?","focus_question":"Which branch?","gap":"Missing branch.","completion_condition":"Read branch."},"source":{"repository":{"owner":"a","repo":"b","commit":"` + strings.Repeat("a", 40) + `"},"files":[{"path":"a.go","content":"package a\n","content_sha256":"` + strings.Repeat("0", 64) + `"}]},"seed":null,"previous":null,"session_limits":{"total_bytes":32768,"total_excerpts":64,"total_scopes":16,"rounds":8},"targets":[{"kind":"symbol","path":"a.go","name":"F","receiver":null}],"budget":{"additional_bytes":8192,"new_excerpts":8,"parse_bytes":1048576,"ast_nodes":50000}}`
}
func TestDirectedStrictTransport(t *testing.T) {
	valid := directedTransportFixture()
	if _, e := DecodeDirectedRequest([]byte(valid)); e != nil {
		t.Fatal(e)
	}
	cases := []string{
		strings.Replace(valid, `"seed":null,`, "", 1),
		strings.Replace(valid, `"receiver":null`, `"receiver":null,"extra":1`, 1),
		strings.Replace(valid, `"question":"Why?"`, `"question":"Why?","question":"Other"`, 1),
		strings.Replace(valid, `"additional_bytes":8192`, `"additional_bytes":0`, 1),
		strings.Replace(valid, `"additional_bytes":8192`, `"additional_bytes":32769`, 1),
		strings.Replace(valid, `"additional_bytes":8192`, `"additional_bytes":1.0`, 1),
		strings.Replace(valid, `"question":"Why?"`, `"question":"\ud800"`, 1),
		strings.Replace(valid, `"question":"Why?"`, `"question":"\udc00"`, 1),
		strings.Replace(valid, `"question":"Why?"`, `"question":"`+strings.Repeat("é", 501)+`"`, 1),
		strings.Replace(valid, `"files":[`, `"files":null,"unknown":[`, 1),
		valid + ` {}`, strings.Repeat(" ", DirectedMaxInputBytes) + valid,
	}
	for i, s := range cases {
		if _, e := DecodeDirectedRequest([]byte(s)); e == nil {
			t.Fatalf("invalid transport %d admitted", i)
		}
	}
	for _, s := range []string{`"question":"�"`, `"question":"\ud83d\ude00"`} {
		if _, e := DecodeDirectedRequest([]byte(strings.Replace(valid, `"question":"Why?"`, s, 1))); e != nil {
			t.Fatal(e)
		}
	}
	// UTF-8 rejection occurs before encoding/json can substitute a replacement rune.
	if _, e := DecodeDirectedRequest(append([]byte(valid), 0xff)); e == nil {
		t.Fatal("invalid UTF8")
	}
}
func TestDirectedTargetShapeAndIdentity(t *testing.T) {
	s := DCScope{Kind: "RANGE", Path: "a.go", ContentSHA256: strings.Repeat("0", 64), StartLine: 2, EndLine: 3, Method: "EXPLICIT_RANGE"}
	a, e := DirectedScopeID("source", s)
	if e != nil {
		t.Fatal(e)
	}
	s.Method = "SUPPLIED_RANGE"
	b, _ := DirectedScopeID("source", s)
	if a == b {
		t.Fatal("method omitted from scope ID")
	}
	x := DCExcerpt{Path: s.Path, ContentSHA256: s.ContentSHA256, StartLine: 2, EndLine: 3}
	id, _ := DirectedExcerptID("source", x)
	v := "external"
	x.OriginID = &v
	x.Text = "other"
	same, _ := DirectedExcerptID("source", x)
	if id != same {
		t.Fatal("content position identity changed by external metadata")
	}
	if ValidateDirectedValue(DCTarget{Kind: "file", Path: "a.go", Name: "hidden"}) == nil {
		t.Fatal("unused variant field")
	}
	bts, e := json.Marshal(DCTarget{Kind: "symbol", Path: "a.go", Name: "F"})
	if e != nil || !strings.Contains(string(bts), `"receiver":null`) {
		t.Fatal("required null receiver")
	}
}

func TestDirectedJSONDepthBound(t *testing.T) {
	for _, n := range []int{64, 65} {
		dec := json.NewDecoder(strings.NewReader(strings.Repeat("[", n) + "0" + strings.Repeat("]", n)))
		err := dcTokens(dec, 0)
		if (err == nil) != (n == 64) {
			t.Fatalf("depth %d: %v", n, err)
		}
	}
}

func TestDirectedInputEnvelopeInclusive(t *testing.T) {
	s := directedTransportFixture()
	padded := strings.Repeat(" ", DirectedMaxInputBytes-len(s)) + s
	if _, e := DecodeDirectedRequest([]byte(padded)); e != nil {
		t.Fatal("inclusive serialized input bound", e)
	}
	if _, e := DecodeDirectedRequest([]byte(" " + padded)); e == nil {
		t.Fatal("oversized serialized input")
	}
}

func TestDirectedCanonicalRejectsCyclicValues(t *testing.T) {
	cyclic := map[string]any{}
	cyclic["self"] = cyclic
	if _, e := DirectedCanonical(cyclic); e == nil {
		t.Fatal("cyclic value")
	}
	if _, e := DirectedCanonical(map[int]string{1: "x"}); e == nil {
		t.Fatal("non-string object keys")
	}
}
