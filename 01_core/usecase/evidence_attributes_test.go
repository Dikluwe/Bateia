/**
 * Crystalline Lineage
 * @prompt 00_nucleo/prompts/01_core/usecase/evidence_attributes_test.md
 * @layer L1
 * @updated 2026-12-18
 */

package usecase

import (
	"testing"
)

func TestEvidenceAttributesAuthoritativeLicensePathIsRootOnly(t *testing.T) {
	if !authoritativeLicensePath("LICENSE.md") {
		t.Fatal("licença na raiz é autoritativa")
	}
	if authoritativeLicensePath("vendor/LICENSE") {
		t.Fatal("licença aninhada não é autoritativa")
	}
	if !allMarkers("abc def", []string{"abc", "def"}) || allMarkers("abc", []string{"abc", "def"}) {
		t.Fatal("allMarkers deve exigir todos os marcadores")
	}
}
