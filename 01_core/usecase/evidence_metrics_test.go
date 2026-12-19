/**
 * Crystalline Lineage
 * @prompt 00_nucleo/prompts/01_core/usecase/evidence_metrics_test.md
 * @layer L1
 * @updated 2026-12-18
 */

package usecase

import (
	"reflect"
	"testing"

	"bateia/01_core/domain"
)

func TestEvidenceMetricsEmptyInputIsDeterministic(t *testing.T) {
	first := EvaluateEvidenceMetrics(domain.AssessmentReport{}, nil, nil)
	second := EvaluateEvidenceMetrics(domain.AssessmentReport{}, nil, nil)
	if !reflect.DeepEqual(first, second) {
		t.Fatalf("métricas divergentes: %+v %+v", first, second)
	}
}
