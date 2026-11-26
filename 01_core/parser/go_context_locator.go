/**
 * Crystalline Lineage
 * @prompt 00_nucleo/prompts/01_core/parser/go_context_locator.md
 * @layer L1
 * @updated 2026-11-16
 */
package parser

import (
	"bateia/01_core/domain"
	"context"
	"errors"
	"go/ast"
	"go/parser"
	"go/token"
	"strings"
	"unicode/utf8"
)

var ErrGoContextParse = errors.New("invalid Go context source")
var ErrGoContextLanguage = errors.New("unsupported context language")

type GoContextLimits struct{ ParseBytes, ASTNodes int }
type GoContextUnit struct {
	Name               string
	Receiver           *string
	StartLine, EndLine int
}
type GoContextIndex struct {
	Units                []GoContextUnit
	ParseBytes, ASTNodes int
}

// LocateGoContext inspects only supplied bytes. Positions ignore //line adjustments.
func LocateGoContext(ctx context.Context, path, content string, limits GoContextLimits) (GoContextIndex, error) {
	empty := GoContextIndex{}
	if ctx == nil {
		return empty, domain.ErrInvalidRunInput
	}
	if err := ctx.Err(); err != nil {
		return empty, err
	}
	if !utf8.ValidString(content) || len(content) > 256<<10 || limits.ParseBytes < 1 || limits.ParseBytes > 1<<20 || limits.ASTNodes < 1 || limits.ASTNodes > 100000 {
		return empty, domain.ErrInvalidRunInput
	}
	if !strings.HasSuffix(path, ".go") {
		return empty, ErrGoContextLanguage
	}
	if len(content) > limits.ParseBytes {
		return empty, domain.ErrDirectedContextWorkLimit
	}
	fset := token.NewFileSet()
	f, e := parser.ParseFile(fset, path, content, 0)
	if err := ctx.Err(); err != nil {
		return empty, err
	}
	if e != nil {
		return GoContextIndex{ParseBytes: len(content)}, ErrGoContextParse
	}
	index := GoContextIndex{Units: []GoContextUnit{}, ParseBytes: len(content)}
	var walkErr error
	ast.Inspect(f, func(n ast.Node) bool {
		if walkErr != nil || n == nil {
			return false
		}
		if e := ctx.Err(); e != nil {
			walkErr = e
			return false
		}
		if index.ASTNodes >= limits.ASTNodes {
			walkErr = domain.ErrDirectedContextWorkLimit
			return false
		}
		index.ASTNodes++
		if fn, ok := n.(*ast.FuncDecl); ok {
			u := GoContextUnit{Name: fn.Name.Name, StartLine: fset.PositionFor(fn.Pos(), false).Line, EndLine: fset.PositionFor(fn.End(), false).Line}
			if fn.Recv != nil && len(fn.Recv.List) > 0 {
				r := goContextReceiver(fn.Recv.List[0].Type)
				u.Receiver = &r
			}
			index.Units = append(index.Units, u)
		}
		return true
	})
	if walkErr != nil {
		index.Units = nil
		return index, walkErr
	}
	return index, nil
}
func goContextReceiver(e ast.Expr) string {
	switch n := e.(type) {
	case *ast.Ident:
		return n.Name
	case *ast.StarExpr:
		return "*" + goContextReceiver(n.X)
	case *ast.IndexExpr:
		return goContextReceiver(n.X)
	case *ast.IndexListExpr:
		return goContextReceiver(n.X)
	case *ast.ParenExpr:
		return goContextReceiver(n.X)
	case *ast.SelectorExpr:
		return goContextReceiver(n.X) + "." + n.Sel.Name
	}
	return ""
}
