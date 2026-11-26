/**
 * Crystalline Lineage
 * @prompt 00_nucleo/prompts/lab/bancada/insights/directed-context-pilot/main.md
 * @layer lab
 * @updated 2026-11-16
 */
package main

import (
	"bytes"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"go/ast"
	"go/parser"
	"go/token"
	"io"
	"os"
	"sort"
	"strings"
	"unicode"
	"unicode/utf8"
)

type span struct {
	Start int `json:"start"`
	End   int `json:"end"`
}
type request struct {
	Path     string   `json:"path"`
	Content  string   `json:"content"`
	SHA256   string   `json:"sha256"`
	Mode     string   `json:"mode"`
	Symbol   string   `json:"symbol"`
	Ranges   []span   `json:"ranges"`
	Question string   `json:"question"`
	Terms    []string `json:"question_terms"`
	Budget   int      `json:"budget"`
}
type excerpt struct {
	span
	Text string `json:"text"`
}
type result struct {
	Status     string    `json:"status"`
	SHA256     string    `json:"sha256"`
	Examined   int       `json:"examined_bytes"`
	Delivered  int       `json:"excerpt_bytes"`
	Scope      []span    `json:"scope"`
	Excerpts   []excerpt `json:"excerpts"`
	Omitted    []span    `json:"omitted"`
	Candidates []span    `json:"candidates,omitempty"`
}

func words(s string) map[string]bool {
	out := map[string]bool{}
	for _, w := range strings.FieldsFunc(strings.ToLower(s), func(r rune) bool { return !unicode.IsLetter(r) && !unicode.IsDigit(r) }) {
		out[w] = true
	}
	return out
}
func complement(scope []span, chosen []excerpt) []span {
	out := []span{}
	for _, s := range scope {
		start := 0
		for line := s.Start; line <= s.End; line++ {
			covered := false
			for _, e := range chosen {
				if e.Start <= line && line <= e.End {
					covered = true
					break
				}
			}
			if !covered && start == 0 {
				start = line
			}
			if covered && start != 0 {
				out = append(out, span{start, line - 1})
				start = 0
			}
		}
		if start != 0 {
			out = append(out, span{start, s.End})
		}
	}
	return out
}
func locate(r request) result {
	o := result{Status: "INVALID_INPUT", Scope: []span{}, Excerpts: []excerpt{}, Omitted: []span{}}
	if r.Budget < 1 || r.Budget > 12288 || len(r.Content) > 256<<10 {
		return o
	}
	if !utf8.ValidString(r.Content) {
		o.Status = "INVALID_UTF8"
		return o
	}
	h := sha256.Sum256([]byte(r.Content))
	o.SHA256 = hex.EncodeToString(h[:])
	if o.SHA256 != r.SHA256 {
		o.Status = "INTEGRITY_ERROR"
		return o
	}
	if !strings.HasSuffix(r.Path, ".go") {
		o.Status = "UNSUPPORTED"
		return o
	}
	if r.Mode != "file" && r.Mode != "symbol" && r.Mode != "range" {
		return o
	}
	if r.Mode != "range" && len(r.Ranges) > 0 {
		return o
	}
	lines := strings.SplitAfter(r.Content, "\n")
	if len(lines) > 0 && lines[len(lines)-1] == "" {
		lines = lines[:len(lines)-1]
	}
	if len(lines) == 0 {
		return o
	}
	o.Examined = len(r.Content)
	text := func(s span) string { return strings.Join(lines[s.Start-1:s.End], "") }
	if r.Mode == "range" {
		if len(r.Ranges) < 1 || len(r.Ranges) > 8 {
			return o
		}
		last := 0
		for _, s := range r.Ranges {
			if s.Start < 1 || s.End < s.Start || s.End > len(lines) || s.Start <= last {
				return o
			}
			last = s.End
		}
		o.Scope = append(o.Scope, r.Ranges...)
		for _, s := range r.Ranges {
			o.Delivered += len(text(s))
		}
		if o.Delivered > r.Budget {
			o.Delivered = 0
			o.Omitted = o.Scope
			o.Status = "BUDGET_EXCEEDED"
			return o
		}
		for _, s := range r.Ranges {
			o.Excerpts = append(o.Excerpts, excerpt{s, text(s)})
		}
		o.Status = "COMPLETE"
		return o
	}
	fset := token.NewFileSet()
	f, err := parser.ParseFile(fset, r.Path, r.Content, parser.ParseComments)
	if err != nil {
		o.Status = "PARSE_ERROR"
		return o
	}
	nodes := 0
	ast.Inspect(f, func(n ast.Node) bool {
		if n != nil {
			nodes++
		}
		return nodes <= 10000
	})
	if nodes > 10000 {
		o.Status = "WORK_LIMIT"
		return o
	}
	pos := func(n ast.Node) span { return span{fset.Position(n.Pos()).Line, fset.Position(n.End()).Line} }
	var scope ast.Node = f
	if r.Mode == "symbol" {
		matches := []*ast.FuncDecl{}
		for _, d := range f.Decls {
			if fn, ok := d.(*ast.FuncDecl); ok && fn.Name.Name == r.Symbol {
				matches = append(matches, fn)
				o.Candidates = append(o.Candidates, pos(fn))
			}
		}
		if len(matches) == 0 {
			o.Status = "NOT_FOUND"
			return o
		}
		if len(matches) > 1 {
			o.Status = "AMBIGUOUS"
			return o
		}
		scope = matches[0]
		o.Scope = []span{pos(scope)}
	} else {
		o.Scope = []span{{1, len(lines)}}
	}
	whole := o.Scope[0]
	if len(text(whole)) <= r.Budget {
		o.Excerpts = append(o.Excerpts, excerpt{whole, text(whole)})
		o.Delivered = len(text(whole))
		o.Status = "COMPLETE"
		return o
	}
	type candidate struct {
		s       span
		matches int
		size    int
	}
	cs := []candidate{}
	seen := map[span]bool{}
	ast.Inspect(scope, func(n ast.Node) bool {
		if n == nil {
			return true
		}
		_, stmt := n.(ast.Stmt)
		_, fn := n.(*ast.FuncDecl)
		_, block := n.(*ast.BlockStmt)
		if (!stmt && !fn) || block {
			return true
		}
		s := pos(n)
		if seen[s] {
			return true
		}
		seen[s] = true
		value := text(s)
		terms := words(value)
		count := 0
		unique := map[string]bool{}
		for _, term := range r.Terms {
			if terms[term] && !unique[term] {
				count++
				unique[term] = true
			}
		}
		cs = append(cs, candidate{s, count, len(value)})
		return true
	})
	sort.Slice(cs, func(i, j int) bool {
		a, b := cs[i], cs[j]
		if a.matches != b.matches {
			return a.matches > b.matches
		}
		if a.size != b.size {
			return a.size < b.size
		}
		if a.s.Start != b.s.Start {
			return a.s.Start < b.s.Start
		}
		return a.s.End < b.s.End
	})
	for _, c := range cs {
		if len(o.Excerpts) >= 8 {
			break
		}
		if o.Delivered+c.size > r.Budget {
			continue
		}
		overlaps := false
		for _, e := range o.Excerpts {
			if c.s.Start <= e.End && e.Start <= c.s.End {
				overlaps = true
				break
			}
		}
		if overlaps {
			continue
		}
		o.Excerpts = append(o.Excerpts, excerpt{c.s, text(c.s)})
		o.Delivered += c.size
	}
	o.Omitted = complement(o.Scope, o.Excerpts)
	o.Status = "PARTIAL"
	return o
}
func main() {
	raw, err := io.ReadAll(io.LimitReader(os.Stdin, (1<<20)+1))
	if err != nil || len(raw) > 1<<20 || !utf8.Valid(raw) {
		fmt.Fprintln(os.Stderr, "invalid input bytes")
		os.Exit(1)
	}
	d := json.NewDecoder(bytes.NewReader(raw))
	d.DisallowUnknownFields()
	var r request
	if d.Decode(&r) != nil {
		os.Exit(1)
	}
	var tail any
	if d.Decode(&tail) != io.EOF {
		os.Exit(1)
	}
	if err = json.NewEncoder(os.Stdout).Encode(locate(r)); err != nil {
		os.Exit(1)
	}
}
