/**
 * Crystalline Lineage
 * @prompt 00_nucleo/prompts/01_core/usecase/evidence_paths.md
 * @layer L1
 * @updated 2026-12-18
 */

package usecase

import (
	"crypto/sha256"
	"encoding/hex"
	pathpkg "path"
	"sort"
	"strings"

	"bateia/01_core/domain"
)

func prioritizeEvidenceTree(tree []domain.DirectoryNode, targets []domain.ExtractionTarget) []domain.DirectoryNode {
	out := append([]domain.DirectoryNode(nil), tree...)
	sort.SliceStable(out, func(i, j int) bool {
		iScore := evidencePathPriority(out[i].Path, targets)
		jScore := evidencePathPriority(out[j].Path, targets)
		if iScore != jScore {
			return iScore > jScore
		}
		return out[i].Path < out[j].Path
	})
	return out
}

// Path priority is a collection heuristic, never evidence of implemented behavior.
func evidencePathPriority(path string, targets []domain.ExtractionTarget) int {
	p := strings.ToLower(slashPath(path))
	score := 0
	if isCodePath(p) && classifyEvidencePath(p) == domain.EvidenceFile {
		score += 20
	}
	score += 5 * len(capabilitiesForPath(p, targets))
	for _, segment := range strings.Split(p, "/") {
		switch segment {
		case "tmp", "temp", "generated", "dist", "build", "benchmark", "benchmarks", "fixtures", "prompts", "vendor", "node_modules":
			if !explicitEvidenceDirectory(p, targets) {
				score -= 100
			}
		}
	}
	return score
}

func explicitEvidenceDirectory(path string, targets []domain.ExtractionTarget) bool {
	directory := pathpkg.Dir(strings.ToLower(slashPath(path)))
	for _, target := range targets {
		if slashPath(target.Path) == slashPath(path) {
			return true
		}
		for _, segment := range strings.Split(directory, "/") {
			switch segment {
			case "tmp", "temp", "generated", "dist", "build", "benchmark", "benchmarks", "fixtures", "prompts", "vendor", "node_modules", "translations":
				for _, capability := range target.Capabilities {
					if phraseMatch(normalizeEvidenceText(capability), segment) {
						return true
					}
				}
			}
		}
	}
	return false
}

func capabilitiesForPath(path string, targets []domain.ExtractionTarget) []string {
	pathNorm := normalizeEvidenceText(path)
	set := map[string]bool{}
	for _, target := range targets {
		for _, capability := range target.Capabilities {
			terms := strings.Fields(normalizeEvidenceText(capability))
			for _, term := range terms {
				if len(term) >= 4 && strings.Contains(pathNorm, term) {
					set[capability] = true
				}
			}
		}
	}
	out := make([]string, 0, len(set))
	for capability := range set {
		out = append(out, capability)
	}
	sort.Strings(out)
	return out
}

func pathDepth(path string) int {
	return len(strings.Split(slashPath(strings.Trim(path, "/")), "/"))
}
func ignoredEvidencePath(path string) bool {
	p := "/" + strings.ToLower(slashPath(path)) + "/"
	return strings.Contains(p, "/vendor/") || strings.Contains(p, "/fixtures/") || strings.Contains(p, "/translations/") || strings.Contains(p, "/node_modules/")
}
func classifyEvidencePath(path string) domain.EvidenceKind {
	p := strings.ToLower(slashPath(path))
	base := pathpkg.Base(p)
	if strings.HasPrefix(base, "readme") || strings.Contains(p, "/docs/") {
		return domain.EvidenceDocumentation
	}
	if authoritativeLicensePath(p) {
		return domain.EvidenceLicense
	}
	if base == "go.mod" || base == "package.json" || base == "cargo.toml" || base == "pyproject.toml" {
		return domain.EvidenceManifest
	}
	if strings.Contains(base, "_test.") || strings.Contains(p, "/test/") || strings.Contains(p, "/tests/") {
		return domain.EvidenceTest
	}
	if strings.Contains(p, "/example") || strings.Contains(p, "/examples/") {
		return domain.EvidenceExample
	}
	return domain.EvidenceFile
}

func isCodePath(path string) bool {
	extension := strings.ToLower(pathpkg.Ext(slashPath(path)))
	switch extension {
	case ".go", ".rs", ".py", ".js", ".jsx", ".ts", ".tsx", ".java", ".kt", ".rb", ".cs", ".c", ".cc", ".cpp", ".cxx", ".h", ".hh", ".hpp", ".hxx", ".ex", ".exs":
		return true
	default:
		return false
	}
}

func slashPath(value string) string {
	return strings.ReplaceAll(value, "\\", "/")
}
func withinKindBudget(paths []string, kinds map[string]domain.EvidenceKind, kind domain.EvidenceKind, b domain.ExtractionBudget) bool {
	group := evidenceBudgetKind(kind)
	count := 0
	for _, p := range paths {
		if evidenceBudgetKind(kinds[p]) == group {
			count++
		}
	}
	limit := b.CodeFiles
	switch group {
	case domain.EvidenceDocumentation:
		limit = b.Documents
	case domain.EvidenceManifest:
		limit = b.Manifests
	case domain.EvidenceTest:
		limit = b.Tests
	}
	return count < limit
}
func evidenceBudgetKind(kind domain.EvidenceKind) domain.EvidenceKind {
	switch kind {
	case domain.EvidenceDocumentation, domain.EvidenceLicense:
		return domain.EvidenceDocumentation
	case domain.EvidenceManifest:
		return domain.EvidenceManifest
	case domain.EvidenceTest, domain.EvidenceExample:
		return domain.EvidenceTest
	default:
		return domain.EvidenceFile
	}
}

func contentHash(content string) string {
	h := sha256.Sum256([]byte(content))
	return hex.EncodeToString(h[:])
}
