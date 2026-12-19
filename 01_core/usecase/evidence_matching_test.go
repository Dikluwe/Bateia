/**
 * Crystalline Lineage
 * @prompt 00_nucleo/prompts/01_core/usecase/evidence_matching_test.md
 * @layer L1
 * @updated 2026-12-18
 */

package usecase

import (
	"testing"
)

func TestEvidenceMatchingRespectsIdentifierBoundaries(t *testing.T) {
	if !exactLexicalPatternMatch("func BuildGraph()", "buildgraph") {
		t.Fatal("identificador inteiro deveria corresponder")
	}
	if exactLexicalPatternMatch("func rebuildgraphs()", "buildgraph") {
		t.Fatal("substring dentro de identificador não deveria corresponder")
	}
	if !isIdentifierByte('_') || isIdentifierByte('-') {
		t.Fatal("classificação de byte de identificador incorreta")
	}
}
