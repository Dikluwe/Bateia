/**
 * Crystalline Lineage
 * @prompt 00_nucleo/prompts/01_core/usecase/evidence_requirement_paths_test.md
 * @layer L1
 * @updated 2026-12-18
 */

package usecase

import (
	"reflect"
	"testing"
)

func TestEvidenceRequirementPathsTokenizeIdentifiers(t *testing.T) {
	got := identifierTokens("Parse_Tree-v2/Graph")
	want := []string{"parse_tree", "v2", "graph"}
	if !reflect.DeepEqual(got, want) {
		t.Fatalf("tokens = %v, quero %v", got, want)
	}
}
