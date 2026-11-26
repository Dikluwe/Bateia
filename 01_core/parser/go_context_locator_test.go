/**
 * Crystalline Lineage
 * @prompt 00_nucleo/prompts/01_core/parser/go_context_locator_test.md
 * @layer L1
 * @updated 2026-11-16
 */
package parser

import (
	"bateia/01_core/domain"
	"context"
	"errors"
	"strings"
	"testing"
)

func TestGoContextPhysicalReceiversAndDeclarations(t *testing.T) {
	source := "package p\r\n// docs\r\n//line forged.go:999999\r\nfunc (*Box[T]) Run() { _ = \"é\" }\r\nfunc (Other) Run() {}\r\nfunc Native()\r\nfunc A() {}; func B() {}"
	index, e := LocateGoContext(context.Background(), "real.go", source, GoContextLimits{1 << 20, 100000})
	if e != nil {
		t.Fatal(e)
	}
	if len(index.Units) != 5 || index.Units[0].StartLine != 4 || index.Units[0].EndLine != 4 || *index.Units[0].Receiver != "*Box" || *index.Units[1].Receiver != "Other" || index.Units[2].Name != "Native" || index.Units[3].StartLine != 7 || index.Units[4].EndLine != 7 {
		t.Fatalf("physical units: %+v", index.Units)
	}
	if index.ParseBytes != len(source) || index.ASTNodes < 1 {
		t.Fatal("work missing")
	}
	exact, e := LocateGoContext(context.Background(), "real.go", source, GoContextLimits{len(source), index.ASTNodes})
	if e != nil || len(exact.Units) != 5 {
		t.Fatal("inclusive work budget", e)
	}
	for _, limits := range []GoContextLimits{{len(source) - 1, 100000}, {len(source), index.ASTNodes - 1}} {
		out, e := LocateGoContext(context.Background(), "real.go", source, limits)
		if !errors.Is(e, domain.ErrDirectedContextWorkLimit) || len(out.Units) > 0 {
			t.Fatal("partial index admitted", e)
		}
	}
}
func TestGoContextNoFallbackAndCancellation(t *testing.T) {
	cases := []struct {
		path, text string
		want       error
	}{{"a.txt", "func F() {}", ErrGoContextLanguage}, {"a.go", "package p\nfunc F(", ErrGoContextParse}, {"a.go", "", ErrGoContextParse}}
	for _, c := range cases {
		index, e := LocateGoContext(context.Background(), c.path, c.text, GoContextLimits{1 << 20, 100000})
		if !errors.Is(e, c.want) || len(index.Units) != 0 {
			t.Fatal(e)
		}
	}
	ctx, cancel := context.WithCancel(context.Background())
	cancel()
	if _, e := LocateGoContext(ctx, "a.go", "package p", GoContextLimits{100, 100}); !errors.Is(e, context.Canceled) {
		t.Fatal(e)
	}
	index, e := LocateGoContext(context.Background(), "a.go", "package p\n// func Fake() {}\nvar s = `func AlsoFake() {}`", GoContextLimits{1000, 1000})
	if e != nil || len(index.Units) != 0 {
		t.Fatal("comment/string definition", e)
	}
	if _, e := LocateGoContext(context.Background(), "a.go", strings.Repeat("x", (256<<10)+1), GoContextLimits{1 << 20, 100000}); !errors.Is(e, domain.ErrInvalidRunInput) {
		t.Fatal(e)
	}
}

type goWalkContext struct {
	context.Context
	calls int
}

func (c *goWalkContext) Err() error {
	c.calls++
	if c.calls > 5 {
		return context.Canceled
	}
	return nil
}
func TestGoContextCancellationDuringWalk(t *testing.T) {
	ctx := &goWalkContext{Context: context.Background()}
	index, e := LocateGoContext(ctx, "a.go", "package p\nfunc F() { println(1); println(2) }", GoContextLimits{1000, 1000})
	if !errors.Is(e, context.Canceled) || len(index.Units) != 0 {
		t.Fatal("walk cancellation", e, index)
	}
}
