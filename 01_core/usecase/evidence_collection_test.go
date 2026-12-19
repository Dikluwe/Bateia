/**
 * Crystalline Lineage
 * @prompt 00_nucleo/prompts/01_core/usecase/evidence_collection_test.md
 * @layer L1
 * @updated 2026-12-18
 */

package usecase

import (
	"testing"

	"bateia/01_core/domain"
)

func TestEvidenceCollectionValidatesDeclaredFileSize(t *testing.T) {
	file := domain.ExtractedFile{Content: "abcd", Size: 4}
	if !validEvidenceFileSize(file, 4) {
		t.Fatal("tamanho coincidente deveria ser válido")
	}
	if validEvidenceFileSize(domain.ExtractedFile{Content: "abcd", Size: 3}, 4) {
		t.Fatal("tamanho declarado divergente deveria ser inválido")
	}
	if validEvidenceFileSize(file, -1) {
		t.Fatal("tamanho de árvore negativo deveria ser inválido")
	}
}
