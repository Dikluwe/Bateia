/**
 * Crystalline Lineage
 * @prompt 00_nucleo/prompts/01_core/usecase/evidence_requirement_paths.md
 * @layer L1
 * @updated 2026-12-18
 */

package usecase

import (
	pathpkg "path"
	"sort"
	"strings"
	"unicode"

	"bateia/01_core/domain"
)

type requirementPathSelection struct {
	query      domain.EvidenceRequirementQuery
	candidates []string
	selected   map[string]bool
}

func canonicalEvidenceTree(tree []domain.DirectoryNode) []domain.DirectoryNode {
	byPath := map[string]domain.DirectoryNode{}
	for _, node := range tree {
		node.Path = slashPath(strings.TrimPrefix(node.Path, "./"))
		if node.Path == "" {
			continue
		}
		if previous, exists := byPath[node.Path]; !exists || (previous.Type != "file" && node.Type == "file") {
			byPath[node.Path] = node
		}
	}
	out := make([]domain.DirectoryNode, 0, len(byPath))
	for _, node := range byPath {
		out = append(out, node)
	}
	sort.Slice(out, func(i, j int) bool {
		if out[i].Path != out[j].Path {
			return out[i].Path < out[j].Path
		}
		return out[i].Type < out[j].Type
	})
	return out
}

func buildRequirementPathSelections(tree []domain.DirectoryNode, queries []domain.EvidenceRequirementQuery) []requirementPathSelection {
	selections := make([]requirementPathSelection, 0, len(queries))
	for _, query := range queries {
		selection := requirementPathSelection{query: query, candidates: []string{}, selected: map[string]bool{}}
		type rankedPath struct {
			path string
			rank int
		}
		ranked := []rankedPath{}
		for _, node := range tree {
			if node.Type != "file" {
				continue
			}
			rank, matched := requirementPathRank(node.Path, query.Terms)
			if !matched || !isRequirementCodePath(node.Path, query.Terms) {
				continue
			}
			ranked = append(ranked, rankedPath{path: node.Path, rank: rank})
		}
		sort.Slice(ranked, func(i, j int) bool {
			if ranked[i].rank != ranked[j].rank {
				return ranked[i].rank < ranked[j].rank
			}
			leftDepth, rightDepth := pathDepth(ranked[i].path), pathDepth(ranked[j].path)
			if leftDepth != rightDepth {
				return leftDepth < rightDepth
			}
			return ranked[i].path < ranked[j].path
		})
		for _, candidate := range ranked {
			selection.candidates = append(selection.candidates, candidate.path)
		}
		selections = append(selections, selection)
	}
	return selections
}

func reserveRequirementPaths(selections []requirementPathSelection, budget domain.ExtractionBudget, paths *[]string, kinds map[string]domain.EvidenceKind, targets map[string]domain.ExtractionTarget, selected map[string]bool, blocked map[string]bool) {
	quota := budget.RequirementFiles
	if quota <= 0 {
		quota = 2
	}
	codeCount := 0
	for _, path := range *paths {
		if kinds[path] == domain.EvidenceFile && isCodePath(path) {
			codeCount++
		}
	}
	for round := 0; round < quota; round++ {
		for index := range selections {
			selection := &selections[index]
			for _, path := range selection.candidates {
				if selection.selected[path] || blocked[path] {
					continue
				}
				if pathDepth(path) > budget.TreeDepth {
					continue
				}
				if selected[path] {
					selection.selected[path] = true
					break
				}
				if codeCount >= budget.CodeFiles {
					break
				}
				kind := classifyEvidencePath(path)
				if !withinKindBudget(*paths, kinds, kind, budget) {
					continue
				}
				*paths = append(*paths, path)
				kinds[path] = kind
				targets[path] = domain.ExtractionTarget{Path: path, Kind: kind, Capabilities: []string{selection.query.Requirement}, Reason: "recuperação dirigida pela regra " + selection.query.RuleID}
				selected[path] = true
				selection.selected[path] = true
				codeCount++
				break
			}
		}
	}
}

func requirementPathRank(path string, terms []string) (int, bool) {
	base := strings.ToLower(pathpkg.Base(slashPath(path)))
	stem := strings.TrimSuffix(base, pathpkg.Ext(base))
	tokens := identifierTokens(stem)
	for _, term := range terms {
		term = strings.ToLower(strings.TrimSpace(pathpkg.Base(slashPath(term))))
		if term != "" && base == term {
			return 0, true
		}
	}
	for _, term := range terms {
		term = strings.ToLower(strings.TrimSpace(pathpkg.Base(slashPath(term))))
		termStem := strings.TrimSuffix(term, pathpkg.Ext(term))
		if termStem != "" && stem == termStem {
			return 1, true
		}
	}
	for _, term := range terms {
		term = strings.ToLower(strings.TrimSpace(pathpkg.Base(slashPath(term))))
		term = strings.TrimSuffix(term, pathpkg.Ext(term))
		for _, token := range tokens {
			if token == term && term != "" {
				return 2, true
			}
		}
	}
	return 0, false
}

func identifierTokens(value string) []string {
	return strings.FieldsFunc(strings.ToLower(value), func(r rune) bool {
		return !unicode.IsLetter(r) && !unicode.IsDigit(r) && r != '_'
	})
}

func isRequirementCodePath(path string, terms []string) bool {
	if isCodePath(path) {
		return true
	}
	base := strings.ToLower(pathpkg.Base(slashPath(path)))
	if pathpkg.Ext(base) != "" {
		return false
	}
	for _, term := range terms {
		termBase := strings.ToLower(strings.TrimSpace(pathpkg.Base(slashPath(term))))
		if pathpkg.Ext(termBase) == "" && base == termBase {
			return true
		}
	}
	return false
}

func finalizeRequirementCoverage(selections []requirementPathSelection, searchComplete bool, examined map[string]bool) []domain.RequirementCollectionCoverage {
	out := make([]domain.RequirementCollectionCoverage, 0, len(selections))
	for _, selection := range selections {
		coverage := domain.RequirementCollectionCoverage{
			RequirementKind: selection.query.RequirementKind, Requirement: selection.query.Requirement, RuleID: selection.query.RuleID,
			SearchComplete: searchComplete, CandidatePaths: append([]string{}, selection.candidates...), ExaminedPaths: []string{}, SkippedPaths: []string{},
		}
		for _, path := range selection.candidates {
			if examined[path] {
				coverage.ExaminedPaths = append(coverage.ExaminedPaths, path)
			} else {
				coverage.SkippedPaths = append(coverage.SkippedPaths, path)
			}
		}
		sort.Strings(coverage.CandidatePaths)
		sort.Strings(coverage.ExaminedPaths)
		sort.Strings(coverage.SkippedPaths)
		switch {
		case !searchComplete || len(coverage.SkippedPaths) > 0:
			coverage.Status = domain.RequirementCollectionIncomplete
			coverage.ReasonCode = "COLLECTION_INCOMPLETE"
		case len(coverage.CandidatePaths) == 0:
			coverage.Status = domain.RequirementNoPlausiblePath
			coverage.ReasonCode = "NO_PLAUSIBLE_PATH"
		default:
			coverage.Status = domain.RequirementTargetedExamined
			coverage.ReasonCode = "TARGETED_EXAMINED"
		}
		out = append(out, coverage)
	}
	return out
}
