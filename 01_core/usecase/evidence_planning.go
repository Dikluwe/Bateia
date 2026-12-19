/**
 * Crystalline Lineage
 * @prompt 00_nucleo/prompts/01_core/usecase/evidence_planning.md
 * @layer L1
 * @updated 2026-12-18
 */

package usecase

import (
	"fmt"
	pathpkg "path"
	"sort"
	"strings"
	"unicode"

	"bateia/01_core/domain"
)

func PlanEvidence(report domain.ScreeningReport) ([]domain.EvidenceExtractionPlan, error) {
	return PlanEvidenceForIdea(domain.IdeaSpec{}, report, DefaultEvidenceRules())
}

func PlanEvidenceForIdea(idea domain.IdeaSpec, report domain.ScreeningReport, catalog domain.CapabilityRuleCatalog) ([]domain.EvidenceExtractionPlan, error) {
	return PlanEvidenceForIdeaAndRepositories(idea, report, catalog, nil)
}

func PlanEvidenceForIdeaAndRepositories(idea domain.IdeaSpec, report domain.ScreeningReport, catalog domain.CapabilityRuleCatalog, includes []string) ([]domain.EvidenceExtractionPlan, error) {
	coverage, err := AnalyzeEvidenceCatalogCoverage(idea, catalog)
	if err != nil {
		return nil, err
	}
	requirementQueries := compileEvidenceRequirementQueries(coverage, catalog)
	capabilities := append([]string(nil), idea.Capabilities...)
	if strings.TrimSpace(idea.Problem) != "" {
		capabilities = append(capabilities, idea.Problem)
	}
	capabilities = uniqueNormalizedStrings(capabilities)
	sort.Strings(capabilities)
	ruleIDs := make([]string, 0, len(capabilities))
	for _, capability := range capabilities {
		if matched := findRule(capability, catalog); matched != nil {
			ruleIDs = append(ruleIDs, matched.ID)
		}
	}
	ruleReason := "amostra geral"
	if len(ruleIDs) > 0 {
		ruleReason = "regras: " + strings.Join(ruleIDs, ",")
	}
	selected := selectEvidenceCandidates(report.Decisions, 10, 2, 16)
	selected = includeEvidenceCandidates(selected, report.Decisions, includes)
	plans := make([]domain.EvidenceExtractionPlan, 0, len(selected))
	for _, decision := range selected {
		ref, err := parseRepositoryReference(decision.Repository)
		if err != nil {
			return nil, err
		}
		candidate := domain.RepositoryCandidate{Owner: ref.Owner, Repo: ref.Repo, CommitID: ref.Commit, URL: "https://github.com/" + ref.Owner + "/" + ref.Repo}
		targets := []domain.ExtractionTarget{
			{Path: "README.md", Kind: domain.EvidenceDocumentation, Capabilities: capabilities, Reason: "documentação principal; " + ruleReason},
			{Path: "LICENSE", Kind: domain.EvidenceLicense, Reason: "licença do candidato"},
			{Path: "go.mod", Kind: domain.EvidenceManifest, Reason: "manifesto reconhecido"},
			{Path: "package.json", Kind: domain.EvidenceManifest, Reason: "manifesto reconhecido"},
			{Path: "Cargo.toml", Kind: domain.EvidenceManifest, Reason: "manifesto reconhecido"},
			{Path: "pyproject.toml", Kind: domain.EvidenceManifest, Reason: "manifesto reconhecido"},
		}
		plans = append(plans, domain.EvidenceExtractionPlan{SchemaVersion: "1", Repository: ref, Candidate: candidate, Decision: decision, Targets: targets, Budget: defaultEvidenceBudget, RequirementQueries: cloneRequirementQueries(requirementQueries)})
	}
	return plans, nil
}

func compileEvidenceRequirementQueries(coverage domain.EvidenceCatalogCoverage, catalog domain.CapabilityRuleCatalog) []domain.EvidenceRequirementQuery {
	rules := make(map[string]domain.CapabilityRule, len(catalog.Rules))
	for _, rule := range catalog.Rules {
		rules[rule.ID] = rule
	}
	queries := []domain.EvidenceRequirementQuery{}
	for _, entry := range coverage.Entries {
		if entry.Status != domain.CatalogCoverageCovered || entry.RuleBasis != domain.EvidenceRuleDeclared {
			continue
		}
		rule, ok := rules[entry.RuleID]
		if !ok || evidenceRuleBasis(rule) != domain.EvidenceRuleDeclared {
			continue
		}
		terms := evidenceRequirementTerms(rule)
		if len(terms) == 0 {
			continue
		}
		queries = append(queries, domain.EvidenceRequirementQuery{RequirementKind: entry.RequirementKind, Requirement: entry.Requirement, RuleID: entry.RuleID, Terms: terms})
	}
	sortRequirementQueries(queries)
	return queries
}

func evidenceRequirementTerms(rule domain.CapabilityRule) []string {
	set := map[string]string{}
	add := func(raw string, hint bool) {
		for _, term := range technicalQueryTerms(raw, hint) {
			key := strings.ToLower(term)
			if _, exists := set[key]; !exists {
				set[key] = term
			}
		}
	}
	for _, value := range rule.TargetHints {
		add(value, true)
		// Preserve the step-0072 C++ header convention without borrowing a
		// proof pattern: an identifier-like header hint may also name its .h
		// spelling. Both terms are still derived solely from TargetHints.
		for _, term := range technicalQueryTerms(value, true) {
			if pathpkg.Ext(term) == "" && strings.Contains(term, "_") {
				add(term+".h", true)
			}
		}
	}
	out := make([]string, 0, len(set))
	for _, value := range set {
		out = append(out, value)
	}
	sort.Slice(out, func(i, j int) bool {
		left, right := strings.ToLower(out[i]), strings.ToLower(out[j])
		if left != right {
			return left < right
		}
		return out[i] < out[j]
	})
	return out
}

func technicalQueryTerms(raw string, hint bool) []string {
	value := strings.TrimSpace(strings.ToLower(slashPath(raw)))
	if value == "" || identityDependentRuleText(value) {
		return nil
	}
	if strings.Contains(value, "/") {
		value = pathpkg.Base(value)
	}
	if strings.ContainsAny(value, " \t\n") {
		return nil
	}
	base := strings.Trim(value, "<>[](){}\"'`,;:*=+&|!?")
	if extension := pathpkg.Ext(base); recognizedCPPQueryExtension(extension) {
		return []string{base}
	}
	if index := strings.LastIndex(base, "::"); index >= 0 {
		base = base[index+2:]
	}
	if index := strings.Index(base, "<"); index >= 0 {
		base = base[:index]
	}
	base = strings.Trim(base, "<>[](){}\"'`,;:*=+&|!?")
	if base == "" || overlyGenericRuleText(normalizeEvidenceText(base)) {
		return nil
	}
	technical := hint || strings.ContainsAny(raw, "_</.:")
	if !technical && len(base) < 4 {
		return nil
	}
	for _, r := range base {
		if !unicode.IsLetter(r) && !unicode.IsDigit(r) && r != '_' && r != '.' && r != '-' {
			return nil
		}
	}
	return []string{base}
}

func recognizedCPPQueryExtension(extension string) bool {
	switch strings.ToLower(extension) {
	case ".h", ".hh", ".hpp", ".hxx", ".c", ".cc", ".cpp", ".cxx":
		return true
	default:
		return false
	}
}

func sortRequirementQueries(queries []domain.EvidenceRequirementQuery) {
	for i := range queries {
		queries[i].Terms = uniqueSortedFolded(queries[i].Terms)
	}
	sort.Slice(queries, func(i, j int) bool {
		left, right := queries[i], queries[j]
		if left.RequirementKind != right.RequirementKind {
			return left.RequirementKind < right.RequirementKind
		}
		ln, rn := normalizeEvidenceText(left.Requirement), normalizeEvidenceText(right.Requirement)
		if ln != rn {
			return ln < rn
		}
		if left.Requirement != right.Requirement {
			return left.Requirement < right.Requirement
		}
		return left.RuleID < right.RuleID
	})
}

func cloneRequirementQueries(input []domain.EvidenceRequirementQuery) []domain.EvidenceRequirementQuery {
	out := make([]domain.EvidenceRequirementQuery, len(input))
	for i, query := range input {
		out[i] = query
		out[i].Terms = append([]string(nil), query.Terms...)
	}
	return out
}

func uniqueSortedFolded(values []string) []string {
	set := map[string]string{}
	for _, value := range values {
		value = strings.TrimSpace(strings.ToLower(value))
		if value != "" {
			set[value] = value
		}
	}
	out := make([]string, 0, len(set))
	for _, value := range set {
		out = append(out, value)
	}
	sort.Strings(out)
	return out
}

func uniqueNormalizedStrings(values []string) []string {
	seen := map[string]bool{}
	out := make([]string, 0, len(values))
	for _, value := range values {
		key := normalizeEvidenceText(value)
		if key == "" || seen[key] {
			continue
		}
		seen[key] = true
		out = append(out, value)
	}
	return out
}

func includeEvidenceCandidates(selected, available []domain.ScreeningDecision, includes []string) []domain.ScreeningDecision {
	byRepository := map[string]domain.ScreeningDecision{}
	for _, decision := range available {
		byRepository[repositoryIdentityKey(decision.Repository)] = decision
	}
	for _, decision := range selected {
		byRepository[repositoryIdentityKey(decision.Repository)] = decision
	}
	seen := map[string]bool{}
	out := append([]domain.ScreeningDecision(nil), selected...)
	for _, decision := range selected {
		seen[repositoryIdentityKey(decision.Repository)] = true
	}
	normalized := make([]string, 0, len(includes))
	for _, repository := range includes {
		repository = repositoryIdentityKey(strings.TrimSpace(repository))
		if repository != "" {
			normalized = append(normalized, repository)
		}
	}
	sort.Strings(normalized)
	for _, repository := range normalized {
		if seen[repository] {
			continue
		}
		decision, ok := byRepository[repository]
		if !ok {
			decision = domain.ScreeningDecision{Repository: repository, Decision: "AUDIT", UncertaintyReasons: []string{"controle incluído explicitamente para calibração"}}
		}
		out = append(out, decision)
		seen[repository] = true
	}
	return out
}

func selectEvidenceCandidates(decisions []domain.ScreeningDecision, auditMax, dropMax, totalMax int) []domain.ScreeningDecision {
	copyDecisions := append([]domain.ScreeningDecision(nil), decisions...)
	sort.SliceStable(copyDecisions, func(i, j int) bool {
		if copyDecisions[i].RankingScore == copyDecisions[j].RankingScore {
			return copyDecisions[i].Repository < copyDecisions[j].Repository
		}
		return copyDecisions[i].RankingScore > copyDecisions[j].RankingScore
	})
	selected := make([]domain.ScreeningDecision, 0, totalMax)
	audits := 0
	for _, d := range copyDecisions {
		if strings.EqualFold(d.Decision, "ADVANCE") || (strings.EqualFold(d.Decision, "AUDIT") && audits < auditMax) {
			selected = append(selected, d)
			if strings.EqualFold(d.Decision, "AUDIT") {
				audits++
			}
		}
	}
	drops := make([]domain.ScreeningDecision, 0)
	for _, d := range copyDecisions {
		if strings.EqualFold(d.Decision, "DROP") {
			drops = append(drops, d)
		}
	}
	sort.Slice(drops, func(i, j int) bool { return drops[i].Repository < drops[j].Repository })
	if len(drops) > dropMax {
		drops = drops[:dropMax]
	}
	selected = append(selected, drops...)
	if len(selected) > totalMax {
		selected = selected[:totalMax]
	}
	return selected
}

func parseRepositoryReference(value string) (domain.CommitRef, error) {
	parts := strings.Split(value, "@")
	if len(parts) > 2 {
		return domain.CommitRef{}, fmt.Errorf("referência de candidato inválida %q", value)
	}
	repo := strings.Split(strings.Trim(parts[0], "/"), "/")
	if len(repo) != 2 || repo[0] == "" || repo[1] == "" {
		return domain.CommitRef{}, fmt.Errorf("repositório inválido %q; use owner/repo@commit", value)
	}
	commit := "HEAD"
	if len(parts) == 2 && strings.TrimSpace(parts[1]) != "" {
		commit = strings.TrimSpace(parts[1])
	}
	return domain.CommitRef{Owner: repo[0], Repo: repo[1], Commit: commit}, nil
}

func validateEvidenceCollectionPlan(plan domain.EvidenceExtractionPlan, requireSchema bool) error {
	if plan.SchemaVersion != "1" && (requireSchema || plan.SchemaVersion != "") {
		return domain.ErrInvalidRunInput
	}
	ref := plan.Repository
	for _, part := range []string{ref.Owner, ref.Repo} {
		if !validSynthesisText(part, 100) || part != normalizeMechanismText(part) || strings.ContainsAny(part, "/\\@ :?#") || part == "." || part == ".." {
			return domain.ErrInvalidRunInput
		}
	}
	if plan.Candidate.Owner != ref.Owner || plan.Candidate.Repo != ref.Repo || plan.Budget.TotalBytes <= 0 {
		return domain.ErrInvalidRunInput
	}
	for _, quota := range []int{plan.Budget.Documents, plan.Budget.Manifests, plan.Budget.CodeFiles, plan.Budget.RequirementFiles, plan.Budget.Tests, plan.Budget.TreeDepth} {
		if quota < 0 {
			return domain.ErrInvalidRunInput
		}
	}
	return nil
}
