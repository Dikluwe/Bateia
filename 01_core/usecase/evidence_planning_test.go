/**
 * Crystalline Lineage
 * @prompt 00_nucleo/prompts/01_core/usecase/evidence_planning_test.md
 * @layer L1
 * @updated 2026-12-18
 */

package usecase

import (
	"testing"
)

func TestEvidencePlanningParsesRepositoryReference(t *testing.T) {
	ref, err := parseRepositoryReference("org/repo@abc")
	if err != nil || ref.Owner != "org" || ref.Repo != "repo" || ref.Commit != "abc" {
		t.Fatalf("referência inesperada: %+v %v", ref, err)
	}
	if ref, err := parseRepositoryReference("org/repo"); err != nil || ref.Commit != "HEAD" {
		t.Fatalf("commit padrão inesperado: %+v %v", ref, err)
	}
	for _, bad := range []string{"repo", "a/b/c", "a/b@c@d"} {
		if _, err := parseRepositoryReference(bad); err == nil {
			t.Fatalf("referência %q deveria ser rejeitada", bad)
		}
	}
	got := uniqueSortedFolded([]string{" B", "a", "b", ""})
	if len(got) != 2 || got[0] != "a" || got[1] != "b" {
		t.Fatalf("normalização inesperada: %v", got)
	}
}
