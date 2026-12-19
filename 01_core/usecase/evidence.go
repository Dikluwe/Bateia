/**
 * Crystalline Lineage
 * @prompt 00_nucleo/prompts/01_core/usecase/evidence.md
 * @layer L1
 * @updated 2026-12-18
 */

package usecase

import (
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"sort"
	"strings"

	"bateia/01_core/domain"
)

var defaultEvidenceBudget = domain.ExtractionBudget{
	Documents: 8, Manifests: 4, CodeFiles: 20, RequirementFiles: 2, Tests: 12,
	TotalBytes: 2 * 1024 * 1024, TreeDepth: 4,
}

func DefaultEvidenceRules() domain.CapabilityRuleCatalog {
	rules := []domain.CapabilityRule{
		rule("dependency-graph", []string{"grafo de dependencias", "dependency graph"}, []string{"dependencygraph", "buildgraph", "dependency graph"}),
		rule("transitive-dependents", []string{"dependentes transitivos", "transitive dependents"}, []string{"transitivedependents", "transitive dependents", "reverse dependencies"}),
		rule("blast-radius", []string{"impacto", "blast radius"}, []string{"blastradius", "impact analysis", "blast radius", "spillover when the change stays in scope", "derived targets ignore additions"}),
		rule("structural-change", []string{"comparacao estrutural de mudancas", "structural change"}, []string{"structuraldiff", "architecture diff", "structural change"}),
		rule("static-analysis", []string{"analise estatica", "static analysis", "analisar codigo sem executar o programa"}, []string{"staticanalyzer", "static analysis", "analyse code without actually running", "ast metrics", "abstract syntax tree metrics"}),
		rule("local-offline", []string{"execucao local", "offline", "local execution"}, []string{"offline", "run locally", "local execution"}),
		rule("agent-mcp", []string{"integracao mcp", "agentes", "model context protocol"}, []string{"mcpserver", "model context protocol", "mcp server"}),
		rule("async-events", []string{"processamento assincrono de eventos", "processar eventos assincronos de servicos", "asynchronous event processing"}, []string{"eventprocessor", "eventdispatcher", "eventhandler", "eventstore", "event queue", "async event", "event driven architecture", "event sourcing", "message bridge"}),
		rule("recipe-import", []string{"organizacao de receitas", "organizar receitas culinarias para uma familia", "importacao de receitas", "recipe import", "recipe organization"}, []string{"recipeimporter", "import recipe", "recipe organizer", "recipe manager", "family recipes", "mealie import", "tandoor import", "nextcloud import", "mela recipes", "recipe keeper", "recipe sage", "repository recipes", "recipe controller"}),
		independentRule("repository-discovery", []string{"descobrir repositorios candidatos", "repository discovery", "software discovery"}, []string{"repositorydiscovery", "candidatefinder", "discover repositories", "search candidates"}),
		independentRule("adoption-decision", []string{"emitir decisao de adocao de componente", "component adoption decision", "dependency adoption gate"}, []string{"adoptiondecision", "adoptiongate", "validate or drop", "go validate drop"}),
		independentRule("grounded-verdict", []string{"julgar candidato com evidencia rastreavel", "evidence grounded verdict", "traceable candidate judgment"}, []string{"groundedverdict", "evidencepointer", "traceable verdict", "evidence grounded judgment"}),
		independentRule("candidate-comparison", []string{"comparar candidatos por criterios", "criteria based candidate comparison", "compare software candidates"}, []string{"candidatecomparison", "comparisonmatrix", "compare candidates", "criteria matrix"}),
		independentRule("human-review-escalation", []string{"escalonar duvida para revisao humana", "human review escalation", "escalate uncertain judgment"}, []string{"humanreviewescalation", "reviewqueue", "escalate uncertainty", "mandatory review"}),
	}
	catalog := domain.CapabilityRuleCatalog{SchemaVersion: "2", Version: "2026-09-07.0040", Rules: rules}
	catalog.Hash = ruleCatalogHash(catalog)
	return catalog
}

func rule(id string, terms, patterns []string) domain.CapabilityRule {
	return domain.CapabilityRule{
		ID: id, Basis: domain.EvidenceRuleDeclared, Family: "software-capability", Provenance: "step-0022-contract", TargetHints: []string{"source symbol", "related test or example"}, CapabilityTerms: terms,
		StrongEvidence: []domain.CapabilityPattern{
			{Kind: domain.EvidenceSymbol, Patterns: patterns},
			{Kind: domain.EvidenceTest, Patterns: patterns},
		},
		SupportingEvidence: []domain.CapabilityPattern{
			{Kind: domain.EvidenceDocumentation, Patterns: patterns},
			{Kind: domain.EvidenceFile, Patterns: patterns},
		},
		NegativeEvidence: []string{"not implemented", "nao implementado", "planned", "roadmap only"},
	}
}

func independentRule(id string, terms, patterns []string) domain.CapabilityRule {
	r := rule(id, terms, patterns)
	r.RequiresIndependent = true
	return r
}

func ruleCatalogHash(c domain.CapabilityRuleCatalog) string {
	c.Hash = ""
	c.Rules = canonicalCapabilityRules(c.Rules)
	b, _ := json.Marshal(c)
	h := sha256.Sum256(b)
	return hex.EncodeToString(h[:])
}

func canonicalCapabilityRules(rules []domain.CapabilityRule) []domain.CapabilityRule {
	out := append([]domain.CapabilityRule(nil), rules...)
	for i := range out {
		if out[i].Basis == "" {
			out[i].Basis = domain.EvidenceRuleDeclared
		}
		out[i].TargetHints = canonicalRuleStrings(out[i].TargetHints)
		out[i].CapabilityTerms = canonicalRuleStrings(out[i].CapabilityTerms)
		out[i].NegativeEvidence = canonicalRuleStrings(out[i].NegativeEvidence)
		out[i].StrongEvidence = canonicalCapabilityPatterns(out[i].StrongEvidence)
		out[i].SupportingEvidence = canonicalCapabilityPatterns(out[i].SupportingEvidence)
	}
	sort.Slice(out, func(i, j int) bool {
		left, _ := json.Marshal(out[i])
		right, _ := json.Marshal(out[j])
		return string(left) < string(right)
	})
	return out
}

func canonicalRuleStrings(values []string) []string {
	out := append([]string(nil), values...)
	sort.Slice(out, func(i, j int) bool {
		left, right := normalizeEvidenceText(out[i]), normalizeEvidenceText(out[j])
		if left != right {
			return left < right
		}
		return out[i] < out[j]
	})
	return out
}

func canonicalCapabilityPatterns(values []domain.CapabilityPattern) []domain.CapabilityPattern {
	out := append([]domain.CapabilityPattern(nil), values...)
	for i := range out {
		out[i].Patterns = canonicalRuleStrings(out[i].Patterns)
	}
	sort.Slice(out, func(i, j int) bool {
		left, _ := json.Marshal(out[i])
		right, _ := json.Marshal(out[j])
		return string(left) < string(right)
	})
	return out
}

func ValidateRuleCatalog(c domain.CapabilityRuleCatalog) error {
	return validateRuleCatalog(c, false)
}

func validateRuleCatalog(c domain.CapabilityRuleCatalog, allowAmbiguousCoverage bool) error {
	if strings.TrimSpace(c.Version) == "" || len(c.Rules) == 0 {
		return fmt.Errorf("catálogo de regras exige version e rules")
	}
	ids := map[string]bool{}
	terms := map[string]string{}
	patterns := map[string]string{}
	for _, r := range c.Rules {
		if strings.TrimSpace(r.ID) == "" || ids[r.ID] {
			return fmt.Errorf("ID de regra vazio ou duplicado: %q", r.ID)
		}
		ids[r.ID] = true
		switch r.Basis {
		case "", domain.EvidenceRuleDeclared, domain.EvidenceRuleHypothesis:
		default:
			return fmt.Errorf("regra %s possui basis inválida: %q", r.ID, r.Basis)
		}
		if c.SchemaVersion == "2" && (strings.TrimSpace(r.Family) == "" || strings.TrimSpace(r.Provenance) == "" || len(r.TargetHints) == 0) {
			return fmt.Errorf("regra %s exige família, proveniência e target_hints", r.ID)
		}
		for _, term := range r.CapabilityTerms {
			n := normalizeEvidenceText(term)
			if n == "" || identityDependentRuleText(term) || overlyGenericRuleText(n) {
				return fmt.Errorf("regra %s contém termo inválido ou dependente de identidade: %q", r.ID, term)
			}
			if owner := terms[n]; !allowAmbiguousCoverage && owner != "" && owner != r.ID {
				return fmt.Errorf("termo duplicado entre %s e %s: %q", owner, r.ID, term)
			}
			terms[n] = r.ID
		}
		for _, group := range append(append([]domain.CapabilityPattern{}, r.StrongEvidence...), r.SupportingEvidence...) {
			for _, pattern := range group.Patterns {
				n := normalizeEvidenceText(pattern)
				if len(pattern) == 0 || len(pattern) > 120 || identityDependentRuleText(pattern) || overlyGenericRuleText(n) {
					return fmt.Errorf("regra %s contém padrão vazio ou longo demais", r.ID)
				}
				if owner := patterns[n]; !allowAmbiguousCoverage && owner != "" && owner != r.ID {
					return fmt.Errorf("padrão duplicado entre %s e %s: %q", owner, r.ID, pattern)
				}
				patterns[n] = r.ID
			}
		}
	}
	if c.Hash != "" && c.Hash != ruleCatalogHash(c) {
		return fmt.Errorf("hash do catálogo não corresponde ao conteúdo")
	}
	return nil
}

func AnalyzeEvidenceCatalogCoverage(idea domain.IdeaSpec, catalog domain.CapabilityRuleCatalog) (domain.EvidenceCatalogCoverage, error) {
	if err := validateRuleCatalog(catalog, true); err != nil {
		return domain.EvidenceCatalogCoverage{}, err
	}
	coverage := domain.EvidenceCatalogCoverage{
		SchemaVersion: "1",
		RulesVersion:  catalog.Version,
		RulesHash:     ruleCatalogHash(catalog),
		Entries:       []domain.CatalogCoverageEntry{},
	}
	type requirement struct {
		kind, original, normalized string
	}
	requirements := make([]requirement, 0, len(idea.Capabilities)+1)
	requirements = append(requirements, requirement{kind: "problem", original: idea.Problem, normalized: normalizeEvidenceText(idea.Problem)})
	for _, capability := range idea.Capabilities {
		requirements = append(requirements, requirement{kind: "capability", original: capability, normalized: normalizeEvidenceText(capability)})
	}
	for _, requirement := range requirements {
		entry := domain.CatalogCoverageEntry{
			RequirementKind: requirement.kind,
			Requirement:     requirement.original,
			Status:          domain.CatalogCoverageGap,
			ReasonCode:      "CATALOG_GAP",
		}
		matches := exactEvidenceRules(requirement.normalized, catalog)
		if len(matches) == 1 {
			basis := evidenceRuleBasis(matches[0])
			entry.RuleID = matches[0].ID
			entry.RuleBasis = basis
			switch basis {
			case domain.EvidenceRuleDeclared:
				entry.Status = domain.CatalogCoverageCovered
				entry.ReasonCode = "COVERED"
			case domain.EvidenceRuleHypothesis:
				entry.Status = domain.CatalogCoverageHypothesis
				entry.ReasonCode = "HYPOTHESIS_ONLY"
			}
		}
		coverage.Entries = append(coverage.Entries, entry)
	}
	sort.Slice(coverage.Entries, func(i, j int) bool {
		left, right := coverage.Entries[i], coverage.Entries[j]
		leftNormalized, rightNormalized := normalizeEvidenceText(left.Requirement), normalizeEvidenceText(right.Requirement)
		if left.RequirementKind != right.RequirementKind {
			return left.RequirementKind < right.RequirementKind
		}
		if leftNormalized != rightNormalized {
			return leftNormalized < rightNormalized
		}
		if left.Requirement != right.Requirement {
			return left.Requirement < right.Requirement
		}
		return left.RuleID < right.RuleID
	})
	return coverage, nil
}

func evidenceRuleBasis(rule domain.CapabilityRule) domain.EvidenceRuleBasis {
	if rule.Basis == "" {
		return domain.EvidenceRuleDeclared
	}
	return rule.Basis
}

func exactEvidenceRules(normalizedRequirement string, catalog domain.CapabilityRuleCatalog) []domain.CapabilityRule {
	if normalizedRequirement == "" {
		return nil
	}
	matches := []domain.CapabilityRule{}
	for _, rule := range catalog.Rules {
		matched := false
		for _, term := range rule.CapabilityTerms {
			if normalizeEvidenceText(term) == normalizedRequirement {
				matched = true
				break
			}
		}
		if matched {
			matches = append(matches, rule)
		}
	}
	sort.Slice(matches, func(i, j int) bool { return matches[i].ID < matches[j].ID })
	return matches
}

func identityDependentRuleText(value string) bool {
	lower := strings.ToLower(strings.TrimSpace(value))
	return strings.Contains(lower, "github.com/") || strings.Contains(lower, "gitlab.com/") || strings.Contains(lower, "http://") || strings.Contains(lower, "https://") || strings.Contains(lower, "@") || strings.Contains(lower, "owner/")
}

func overlyGenericRuleText(value string) bool {
	switch value {
	case "tool", "software", "repository", "repo", "manager", "controller", "service", "search", "evaluation", "avaliacao", "component", "componente":
		return true
	}
	return false
}
