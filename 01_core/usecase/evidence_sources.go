/**
 * Crystalline Lineage
 * @prompt 00_nucleo/prompts/01_core/usecase/evidence_sources.md
 * @layer L1
 * @updated 2026-12-18
 */

package usecase

import (
	"fmt"
	"sort"
	"strings"
	"unicode"

	"bateia/01_core/domain"
)

func opaqueRuleSignal(item domain.CollectedEvidence, rule domain.CapabilityRule) bool {
	path := normalizeEvidenceText(item.Path)
	for _, hint := range rule.TargetHints {
		if exactLexicalPatternMatch(path, normalizeEvidenceText(hint)) {
			return true
		}
	}
	patterns := []string{}
	for _, group := range append(append([]domain.CapabilityPattern{}, rule.StrongEvidence...), rule.SupportingEvidence...) {
		patterns = append(patterns, group.Patterns...)
	}
	raw := strings.Join(strings.Fields(item.Content), " ")
	for _, pattern := range patterns {
		if exactLexicalPatternMatch(raw, pattern) {
			return true
		}
	}
	return false
}

func truncateSnippet(value string) string {
	value = strings.Join(strings.Fields(value), " ")
	if len(value) > 240 {
		return value[:240]
	}
	return value
}

func sourceFromItem(item domain.CollectedEvidence, kind domain.EvidenceKind, rule string, strength float64, snippet string) domain.EvidenceSource {
	line := 0
	if snippet != "" {
		for index, text := range strings.Split(item.Content, "\n") {
			if truncateSnippet(text) == snippet {
				line = index + 1
				break
			}
		}
	}
	return domain.EvidenceSource{Kind: kind, Ref: item.Ref, Path: item.Path, Line: line, Snippet: snippet, RuleID: rule, ContentHash: item.ContentHash, Strength: strength}
}

func sourceFromMatch(item domain.CollectedEvidence, kind domain.EvidenceKind, rule string, strength float64, match locatedEvidenceMatch) domain.EvidenceSource {
	return domain.EvidenceSource{
		Kind: kind, Ref: item.Ref, Path: item.Path, Symbol: match.Symbol,
		Line: match.Line, Snippet: match.Snippet, RuleID: rule,
		MatchedPattern: match.Pattern, MatchClass: match.Class,
		ContentHash: item.ContentHash, Strength: strength,
	}
}
func strengthFor(kind domain.EvidenceKind, path string) float64 {
	if ignoredEvidencePath(path) {
		return .05
	}
	switch kind {
	case domain.EvidenceTest, domain.EvidenceTestImplementation:
		return .6
	case domain.EvidenceSymbol:
		return .6
	case domain.EvidenceExample:
		return .5
	case domain.EvidenceManifest:
		return .7
	case domain.EvidenceDocumentation:
		return .4
	case domain.EvidenceRepository:
		return .1
	default:
		return .2
	}
}
func supportingStrength(kind domain.EvidenceKind, path string) float64 {
	strength := strengthFor(kind, path)
	if strength > .4 {
		return .4
	}
	return strength
}
func dedupeSources(in []domain.EvidenceSource) []domain.EvidenceSource {
	seen := map[string]bool{}
	out := make([]domain.EvidenceSource, 0, len(in))
	sort.SliceStable(in, func(i, j int) bool {
		leftClass, rightClass := evidenceMatchClassRank(in[i].MatchClass), evidenceMatchClassRank(in[j].MatchClass)
		if leftClass != rightClass {
			return leftClass < rightClass
		}
		if in[i].Path != in[j].Path {
			return in[i].Path < in[j].Path
		}
		if in[i].Line != in[j].Line {
			return in[i].Line < in[j].Line
		}
		if in[i].MatchedPattern != in[j].MatchedPattern {
			return in[i].MatchedPattern < in[j].MatchedPattern
		}
		if in[i].Snippet != in[j].Snippet {
			return in[i].Snippet < in[j].Snippet
		}
		if in[i].Strength != in[j].Strength {
			return in[i].Strength > in[j].Strength
		}
		return in[i].Kind < in[j].Kind
	})
	for _, s := range in {
		key := fmt.Sprintf("%s|%d|%s|%s|%s|%s", s.Path, s.Line, s.MatchedPattern, s.MatchClass, s.Snippet, s.Kind)
		if !seen[key] {
			seen[key] = true
			out = append(out, s)
		}
	}
	return out
}

func evidenceMatchClassRank(class domain.EvidenceMatchClass) int {
	switch class {
	case domain.EvidenceMatchStrongContent:
		return 0
	case domain.EvidenceMatchSupportingContent:
		return 1
	case domain.EvidenceMatchDocumentation:
		return 2
	case domain.EvidenceMatchPathOnly:
		return 3
	default:
		// Legacy non-rule sources retain their historical relative ordering.
		return 4
	}
}
func evidenceScores(s []domain.EvidenceSource) (float64, float64, int) {
	max, total := 0.0, 0.0
	files := map[string]bool{}
	for _, x := range s {
		if x.Strength > max {
			max = x.Strength
		}
		if !files[x.Path] {
			total = 1 - (1-total)*(1-x.Strength)
			files[x.Path] = true
		}
	}
	return max, total, len(files)
}
func maxStrength(s []domain.EvidenceSource) float64 { m, _, _ := evidenceScores(s); return m }
func capabilityResult(c string, status domain.EvidenceStatus, s []domain.EvidenceSource, confidence float64, explanation string) domain.CapabilityEvidence {
	sources := append([]domain.EvidenceSource(nil), s...)
	if sources == nil {
		sources = []domain.EvidenceSource{}
	}
	return domain.CapabilityEvidence{Capability: c, Status: status, Sources: sources, Confidence: confidence, Explanation: explanation}
}
func normalizeEvidenceText(s string) string {
	var b strings.Builder
	for _, r := range strings.ToLower(s) {
		r = foldEvidenceRune(r)
		if unicode.IsLetter(r) || unicode.IsDigit(r) {
			b.WriteRune(r)
		} else {
			b.WriteByte(' ')
		}
	}
	return strings.Join(strings.Fields(b.String()), " ")
}
func foldEvidenceRune(r rune) rune {
	switch r {
	case 'à', 'á', 'â', 'ã', 'ä', 'å':
		return 'a'
	case 'ç':
		return 'c'
	case 'è', 'é', 'ê', 'ë':
		return 'e'
	case 'ì', 'í', 'î', 'ï':
		return 'i'
	case 'ñ':
		return 'n'
	case 'ò', 'ó', 'ô', 'õ', 'ö':
		return 'o'
	case 'ù', 'ú', 'û', 'ü':
		return 'u'
	case 'ý', 'ÿ':
		return 'y'
	}
	return r
}
func phraseMatch(normalized, pattern string) bool {
	return strings.Contains(" "+normalized+" ", " "+normalizeEvidenceText(pattern)+" ")
}
func matchesAny(normalized string, patterns []string) bool {
	for _, p := range patterns {
		n := normalizeEvidenceText(p)
		if phraseMatch(normalized, n) || strings.Contains(strings.ReplaceAll(normalized, " ", ""), strings.ReplaceAll(n, " ", "")) {
			return true
		}
	}
	return false
}
func firstLine(content string, patterns []string) string {
	for _, line := range strings.Split(content, "\n") {
		if matchesAny(normalizeEvidenceText(line), patterns) {
			line = strings.Join(strings.Fields(line), " ")
			if len(line) > 240 {
				line = line[:240]
			}
			return line
		}
	}
	return ""
}
