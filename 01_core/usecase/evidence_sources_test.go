/**
 * Crystalline Lineage
 * @prompt 00_nucleo/prompts/01_core/usecase/evidence_sources_test.md
 * @layer L1
 * @updated 2026-12-18
 */

package usecase

import (
	"strings"
	"testing"
)

func TestEvidenceSourcesNormalizeAndTruncate(t *testing.T) {
	if got := normalizeEvidenceText("  Análise,  ESTÁTICA! "); got != "analise estatica" {
		t.Fatalf("normalização = %q", got)
	}
	if !phraseMatch("a analise estatica de codigo", "Análise Estática") {
		t.Fatal("frase normalizada deveria corresponder")
	}
	if got := truncateSnippet(strings.Repeat("x", 300)); len(got) != 240 {
		t.Fatalf("tamanho do trecho = %d", len(got))
	}
}
