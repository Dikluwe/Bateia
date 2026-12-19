/**
 * Crystalline Lineage
 * @prompt 00_nucleo/prompts/01_core/usecase/evidence_metrics.md
 * @layer L1
 * @updated 2026-12-18
 */

package usecase

import (
	"bateia/01_core/domain"
)

func EvaluateEvidenceMetrics(report domain.AssessmentReport, bundles []domain.EvidenceBundle, judgments []domain.EvidenceJudgment) domain.EvidenceMetrics {
	metrics := domain.EvidenceMetrics{}
	judgmentByKey := map[string]domain.EvidenceJudgment{}
	for _, judgment := range judgments {
		judgmentByKey[repositoryIdentityKey(judgment.Repository)+"|"+normalizeEvidenceText(judgment.Capability)] = judgment
	}
	provenReviewed, provenCorrect := 0, 0
	absentReviewed, falseAbsent := 0, 0
	total, inconclusive, sources, traced := 0, 0, 0, 0
	componentsReviewed, componentsCorrect := 0, 0
	for _, assessment := range report.Assessments {
		repo := assessment.Repository.Owner + "/" + assessment.Repository.Repo
		evidenceSet := make([]domain.CapabilityEvidence, 0, len(assessment.Capabilities)+1)
		if assessment.ProblemAlignment.Capability != "" {
			evidenceSet = append(evidenceSet, assessment.ProblemAlignment)
		}
		evidenceSet = append(evidenceSet, assessment.Capabilities...)
		for _, evidence := range evidenceSet {
			total++
			if evidence.Status == domain.EvidenceInconclusive {
				inconclusive++
			}
			if evidence.Status == domain.EvidenceProven {
				metrics.ProvenCount++
			}
			for _, source := range evidence.Sources {
				sources++
				if source.Ref.Owner != "" && source.Ref.Repo != "" && source.Ref.Commit != "" && source.Ref.Commit != "HEAD" && source.Path != "" && source.ContentHash != "" {
					traced++
				}
			}
			if judgment, ok := judgmentByKey[repo+"|"+normalizeEvidenceText(evidence.Capability)]; ok {
				if evidence.Status == domain.EvidenceProven {
					provenReviewed++
					if judgment.Expected == domain.EvidenceProven {
						provenCorrect++
					}
				}
				if evidence.Status == domain.EvidenceAbsent {
					absentReviewed++
					if judgment.Expected != domain.EvidenceAbsent {
						falseAbsent++
					}
				}
				if judgment.ComponentValid != nil && assessmentHasComponent(assessment, evidence.Capability) {
					componentsReviewed++
					if *judgment.ComponentValid {
						componentsCorrect++
					}
				}
			}
		}
	}
	if provenReviewed > 0 {
		value := float64(provenCorrect) / float64(provenReviewed)
		metrics.EvidencePrecision = &value
	}
	if absentReviewed > 0 {
		value := float64(falseAbsent) / float64(absentReviewed)
		metrics.FalseAbsenceRate = &value
	}
	if total > 0 {
		metrics.InconclusiveRate = float64(inconclusive) / float64(total)
	}
	if sources > 0 {
		metrics.SourceTraceRate = float64(traced) / float64(sources)
	}
	planned, completed := 0, 0
	for _, bundle := range bundles {
		for _, target := range bundle.Targets {
			planned++
			if target.Status == domain.TargetCollected || target.Status == domain.TargetNotFound {
				completed++
			}
		}
	}
	if planned > 0 {
		metrics.BudgetCompletion = float64(completed) / float64(planned)
	}
	if componentsReviewed > 0 {
		value := float64(componentsCorrect) / float64(componentsReviewed)
		metrics.ComponentPrecision = &value
	}
	metrics.SampleSufficient = metrics.ProvenCount >= 10
	return metrics
}

func assessmentHasComponent(assessment domain.CandidateAssessment, capability string) bool {
	for _, component := range assessment.ReusableParts {
		for _, covered := range component.Capabilities {
			if normalizeEvidenceText(covered) == normalizeEvidenceText(capability) {
				return true
			}
		}
	}
	return false
}
