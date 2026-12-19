/**
 * Crystalline Lineage
 * @prompt 00_nucleo/prompts/01_core/usecase/evidence_paths_test.md
 * @layer L1
 * @updated 2026-12-18
 */

package usecase

import (
	"testing"

	"bateia/01_core/domain"
)

func TestEvidencePathsClassifyAndMeasureDepth(t *testing.T) {
	if got := classifyEvidencePath("README.md"); got != domain.EvidenceDocumentation {
		t.Fatalf("README classificado como %v", got)
	}
	if got := classifyEvidencePath("LICENSE"); got != domain.EvidenceLicense {
		t.Fatalf("LICENSE classificado como %v", got)
	}
	if got := pathDepth(`a\b/c/`); got != 3 {
		t.Fatalf("profundidade = %d", got)
	}
}
