/**
 * Crystalline Lineage
 * @prompt 00_nucleo/prompts/01_core/usecase/evidence_assessment.md
 * @layer L1
 * @updated 2026-12-18
 */

package usecase

import (
	"fmt"
	"sort"
	"strings"

	"bateia/01_core/domain"
)

func AssessEvidence(idea domain.IdeaSpec, screening domain.ScreeningReport, bundles []domain.EvidenceBundle, catalog domain.CapabilityRuleCatalog) (domain.AssessmentReport, error) {
	coverage, err := AnalyzeEvidenceCatalogCoverage(idea, catalog)
	if err != nil {
		return domain.AssessmentReport{}, err
	}
	catalog.Hash = coverage.RulesHash
	decisionByRepo := map[string]domain.ScreeningDecision{}
	for _, d := range screening.Decisions {
		decisionByRepo[repositoryIdentityKey(d.Repository)] = d
	}
	report := domain.AssessmentReport{SchemaVersion: "1", RulesVersion: catalog.Version, RulesHash: catalog.Hash, CatalogCoverage: coverage, Assessments: []domain.CandidateAssessment{}}
	for _, bundle := range bundles {
		if err := validateEvidenceBundle(bundle); err != nil {
			return domain.AssessmentReport{}, err
		}
		decision, ok := decisionByRepo[bundle.Repository.Owner+"/"+bundle.Repository.Repo]
		if !ok {
			decision = bundle.Plan.Decision
		}
		assessment := domain.CandidateAssessment{
			Repository: bundle.Repository, ScreeningDecision: decision,
			Capabilities: []domain.CapabilityEvidence{}, Constraints: []domain.ConstraintEvidence{},
			ReusableParts: []domain.ReusableComponent{}, Gaps: []string{},
			Failures: append([]domain.ExecutionFailure(nil), bundle.Failures...),
		}
		assessment.ProblemAlignment = assessCapability(idea.Problem, bundle, findRule(idea.Problem, catalog))
		capabilities := append([]string(nil), idea.Capabilities...)
		sort.Slice(capabilities, func(i, j int) bool {
			left, right := normalizeEvidenceText(capabilities[i]), normalizeEvidenceText(capabilities[j])
			if left != right {
				return left < right
			}
			return capabilities[i] < capabilities[j]
		})
		for _, capability := range capabilities {
			e := assessCapability(capability, bundle, findRule(capability, catalog))
			assessment.Capabilities = append(assessment.Capabilities, e)
			if catalogCoverageStatus(coverage, "capability", capability) == domain.CatalogCoverageCovered && e.Status != domain.EvidenceProven && e.ReasonCode != "COLLECTION_INCOMPLETE" {
				assessment.Gaps = append(assessment.Gaps, capability)
			}
			if e.Status == domain.EvidenceProven {
				if s, ok := strongestReusableSource(e.Sources); ok {
					assessment.ReusableParts = append(assessment.ReusableParts, domain.ReusableComponent{Name: s.Symbol, Kind: "symbol", Path: s.Path, Symbols: []string{s.Symbol}, Capabilities: []string{capability}, Evidence: []domain.EvidenceSource{s}})
				}
			}
		}
		for _, constraint := range idea.Constraints {
			assessment.Constraints = append(assessment.Constraints, domain.ConstraintEvidence{Constraint: constraint, Evidence: assessConstraint(constraint, bundle)})
		}
		for _, nonGoal := range idea.NonGoals {
			assessment.Constraints = append(assessment.Constraints, domain.ConstraintEvidence{Constraint: "non_goal: " + nonGoal, Evidence: assessNonGoal(nonGoal, bundle)})
		}
		assessment.License = assessLicense(bundle)
		assessment.Maintenance = assessMaintenance(bundle)
		assessment.Operation = assessOperation(bundle)
		report.Assessments = append(report.Assessments, assessment)
	}
	return report, nil
}

func catalogCoverageStatus(coverage domain.EvidenceCatalogCoverage, kind, requirement string) domain.CatalogCoverageStatus {
	normalized := normalizeEvidenceText(requirement)
	for _, entry := range coverage.Entries {
		if entry.RequirementKind == kind && normalizeEvidenceText(entry.Requirement) == normalized {
			return entry.Status
		}
	}
	return domain.CatalogCoverageGap
}

func catalogLimitedEvidence(evidence domain.CapabilityEvidence) bool {
	return evidence.ReasonCode == "CATALOG_GAP" || evidence.ReasonCode == "HYPOTHESIS_ONLY"
}

func validateEvidenceBundle(bundle domain.EvidenceBundle) error {
	if bundle.Repository.Owner == "" || bundle.Repository.Repo == "" || bundle.Repository.Commit == "" || bundle.Repository.Commit == "HEAD" {
		return fmt.Errorf("bundle exige repository em commit imutável")
	}
	for _, item := range bundle.Items {
		if item.Ref != bundle.Repository {
			return fmt.Errorf("fonte %s não pertence ao commit do bundle", item.Path)
		}
		if digest, ok := evidenceDigest(item.ContentHash); !ok || digest != contentHash(item.Content) {
			return fmt.Errorf("hash de conteúdo inválido em %s", item.Path)
		}
	}
	return nil
}

func repositoryIdentityKey(value string) string {
	return strings.SplitN(value, "@", 2)[0]
}

func strongestReusableSource(sources []domain.EvidenceSource) (domain.EvidenceSource, bool) {
	var best domain.EvidenceSource
	found := false
	for _, source := range sources {
		if source.Kind != domain.EvidenceSymbol || source.Symbol == "" || source.Path == "" {
			continue
		}
		if !found || source.Strength > best.Strength || (source.Strength == best.Strength && source.Path < best.Path) {
			best, found = source, true
		}
	}
	return best, found
}

func findRule(capability string, catalog domain.CapabilityRuleCatalog) *domain.CapabilityRule {
	matches := exactEvidenceRules(normalizeEvidenceText(capability), catalog)
	if len(matches) != 1 {
		return nil
	}
	matched := matches[0]
	return &matched
}

func assessCapability(capability string, bundle domain.EvidenceBundle, rule *domain.CapabilityRule) domain.CapabilityEvidence {
	if rule == nil {
		result := capabilityResult(capability, domain.EvidenceInconclusive, nil, 0, "o catálogo não possui regra declarada única e segura para este requisito")
		result.ReasonCode = "CATALOG_GAP"
		return result
	}
	var sources []domain.EvidenceSource
	negative := false
	lexicalOpaque := false
	for _, item := range bundle.Items {
		itemSourceCount := len(sources)
		if explicitNegativeMatch(item.Content, *rule) {
			negative = true
			if match, ok := firstAdmissibleContentMatch(item, rule.CapabilityTerms, domain.EvidenceMatchSupportingContent, false); ok {
				sources = append(sources, sourceFromMatch(item, item.Kind, rule.ID, .5, match))
			}
		}
		strongSourceCount := len(sources)
		for _, group := range rule.StrongEvidence {
			for _, match := range locateRuleContentMatches(item, group, domain.EvidenceMatchStrongContent) {
				kind := group.Kind
				if item.Kind == domain.EvidenceTest {
					kind = domain.EvidenceTestImplementation
				}
				sources = append(sources, sourceFromMatch(item, kind, rule.ID, strengthFor(kind, item.Path), match))
			}
		}
		strongLocated := len(sources) > strongSourceCount
		pendingSupporting := []domain.EvidenceSource{}
		for _, group := range rule.SupportingEvidence {
			for _, match := range locateRuleContentMatches(item, group, domain.EvidenceMatchSupportingContent) {
				strength := supportingStrength(item.Kind, item.Path)
				pendingSupporting = append(pendingSupporting, sourceFromMatch(item, item.Kind, rule.ID, strength, match))
			}
		}
		// Supporting tokens in source code (for example a common type name)
		// only corroborate a substantive match in that file. Documentation is
		// independently useful, but retains its lower authority class.
		if strongLocated || item.Kind == domain.EvidenceDocumentation {
			sources = append(sources, pendingSupporting...)
		}
		if len(sources) == itemSourceCount && opaqueRuleSignal(item, *rule) {
			lexicalOpaque = true
		}
	}
	sources = dedupeSources(sources)
	if evidenceRuleBasis(*rule) == domain.EvidenceRuleHypothesis {
		status := domain.EvidenceInconclusive
		if len(sources) > 0 {
			status = domain.EvidencePartial
		}
		result := capabilityResult(capability, status, sources, maxStrength(sources), "regra hipotética localizou somente indícios sem autoridade para concluir presença ou ausência")
		result.ReasonCode = "HYPOTHESIS_ONLY"
		return result
	}
	if negative {
		return capabilityResult(capability, domain.EvidenceConflict, sources, maxStrength(sources), "evidência negativa explícita conflita com a capacidade ou restrição")
	}
	if requirementCollectionIncomplete(bundle, capability, rule.ID) && len(sources) == 0 {
		result := capabilityResult(capability, domain.EvidenceInconclusive, nil, 0, "coleta dirigida incompleta; caminhos plausíveis permaneceram sem exame")
		result.ReasonCode = "COLLECTION_INCOMPLETE"
		return result
	}
	targetedExamined := requirementTargetedExamined(bundle, capability, rule.ID)
	if !bundleConclusive(bundle) && (!targetedExamined || len(sources) == 0) {
		result := capabilityResult(capability, domain.EvidenceInconclusive, sources, maxStrength(sources), "coleta incompleta ou com falha; ausência não pode ser concluída")
		result.ReasonCode = "COLLECTION_INCOMPLETE"
		return result
	}
	if len(sources) == 0 && lexicalOpaque {
		result := capabilityResult(capability, domain.EvidenceInconclusive, nil, 0, "o arquivo ou bytes recuperados contêm apenas sinais que o localizador lexical não pode atribuir com segurança")
		result.ReasonCode = "LEXICAL_MATCH_OPAQUE"
		return result
	}
	// These sources locate declarations, not verified behavior. Independent lexical
	// matches cannot promote a capability to PROVEN, regardless of their sum.
	_, combined, _ := evidenceScores(sources)
	if combined > .65 {
		combined = .65
	}
	if combined >= 0.50 {
		return capabilityResult(capability, domain.EvidencePartial, sources, combined, "símbolo, teste ou indício localizado; comportamento não verificado (avaliação lexical)")
	}
	if len(sources) > 0 {
		result := capabilityResult(capability, domain.EvidenceInconclusive, sources, combined, "sinais fracos impedem concluir presença ou ausência")
		result.ReasonCode = "INSUFFICIENT_EVIDENCE"
		return result
	}
	return capabilityResult(capability, domain.EvidenceAbsent, sources, combined, "busca concluída no orçamento declarado sem evidência suficiente")
}

func requirementCollectionIncomplete(bundle domain.EvidenceBundle, requirement, ruleID string) bool {
	normalized := normalizeEvidenceText(requirement)
	for _, coverage := range bundle.RequirementCoverage {
		if coverage.RuleID == ruleID && normalizeEvidenceText(coverage.Requirement) == normalized {
			return coverage.Status == domain.RequirementCollectionIncomplete || !coverage.SearchComplete || len(coverage.SkippedPaths) > 0
		}
	}
	return false
}

func requirementTargetedExamined(bundle domain.EvidenceBundle, requirement, ruleID string) bool {
	normalized := normalizeEvidenceText(requirement)
	for _, coverage := range bundle.RequirementCoverage {
		if coverage.RuleID == ruleID && normalizeEvidenceText(coverage.Requirement) == normalized {
			return coverage.Status == domain.RequirementTargetedExamined && coverage.SearchComplete && len(coverage.SkippedPaths) == 0
		}
	}
	return false
}

func explicitNegativeMatch(content string, rule domain.CapabilityRule) bool {
	patterns := append([]string(nil), rule.CapabilityTerms...)
	for _, group := range append(append([]domain.CapabilityPattern{}, rule.StrongEvidence...), rule.SupportingEvidence...) {
		patterns = append(patterns, group.Patterns...)
	}
	for _, line := range strings.Split(content, "\n") {
		normalized := normalizeEvidenceText(line)
		if matchesAny(normalized, patterns) && negativeLocalOperation(normalized) {
			return true
		}
		for _, negative := range rule.NegativeEvidence {
			if phraseMatch(normalized, negative) && matchesAny(normalized, patterns) {
				return true
			}
		}
	}
	return false
}

func bundleConclusive(bundle domain.EvidenceBundle) bool {
	if !bundle.Complete || !bundle.TreeComplete || len(bundle.Failures) > 0 {
		return false
	}
	for _, target := range bundle.Targets {
		if len(target.Target.Capabilities) == 0 {
			continue
		}
		if target.Status != domain.TargetCollected && target.Status != domain.TargetNotFound {
			return false
		}
	}
	return true
}
