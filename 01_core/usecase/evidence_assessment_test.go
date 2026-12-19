/**
 * Crystalline Lineage
 * @prompt 00_nucleo/prompts/01_core/usecase/evidence_assessment_test.md
 * @layer L1
 * @updated 2026-12-18
 */

package usecase

import (
	"testing"

	"bateia/01_core/domain"
)

func TestEvidenceAssessmentBundleConclusiveRequiresCompleteness(t *testing.T) {
	if bundleConclusive(domain.EvidenceBundle{}) {
		t.Fatal("bundle incompleto não é conclusivo")
	}
	if !bundleConclusive(domain.EvidenceBundle{Complete: true, TreeComplete: true}) {
		t.Fatal("bundle completo e sem falhas é conclusivo")
	}
	if repositoryIdentityKey("org/repo@abc") != "org/repo" {
		t.Fatal("identidade deve ignorar o commit")
	}
}
