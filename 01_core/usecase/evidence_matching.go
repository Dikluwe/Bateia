/**
 * Crystalline Lineage
 * @prompt 00_nucleo/prompts/01_core/usecase/evidence_matching.md
 * @layer L1
 * @updated 2026-12-18
 */

package usecase

import (
	"strings"

	"bateia/01_core/domain"
)

type locatedEvidenceMatch struct {
	Pattern string
	Symbol  string
	Line    int
	Snippet string
	Class   domain.EvidenceMatchClass
}

func locateRuleContentMatches(item domain.CollectedEvidence, group domain.CapabilityPattern, class domain.EvidenceMatchClass) []locatedEvidenceMatch {
	switch group.Kind {
	case domain.EvidenceTest:
		if item.Kind != domain.EvidenceTest {
			return nil
		}
	case domain.EvidenceSymbol:
		if item.Kind != domain.EvidenceFile && item.Kind != domain.EvidenceExample && item.Kind != domain.EvidenceTest {
			return nil
		}
	default:
		if item.Kind != group.Kind {
			return nil
		}
	}
	if item.Kind == domain.EvidenceDocumentation {
		class = domain.EvidenceMatchDocumentation
	}

	rawLines := strings.Split(item.Content, "\n")
	codeLines := lexicalCodeLines(item.Content)
	matches := make([]locatedEvidenceMatch, 0)
	patterns := canonicalRuleStrings(group.Patterns)
	for index, raw := range rawLines {
		searchable := codeLines[index]
		if class == domain.EvidenceMatchDocumentation {
			searchable = raw
		}
		if strings.HasPrefix(strings.TrimSpace(searchable), "#") && class != domain.EvidenceMatchDocumentation {
			continue
		}
		for _, pattern := range patterns {
			if !exactLexicalPatternMatch(searchable, pattern) {
				continue
			}
			symbol := ""
			if group.Kind == domain.EvidenceSymbol || group.Kind == domain.EvidenceTest {
				if !supportedSymbolOccurrence(searchable, pattern, group.Kind == domain.EvidenceTest) {
					continue
				}
				symbol = declaredOrMatchedSymbol(searchable, pattern)
			}
			matches = append(matches, locatedEvidenceMatch{
				Pattern: pattern, Symbol: symbol, Line: index + 1,
				Snippet: truncateSnippet(raw), Class: class,
			})
		}
	}
	return matches
}

func firstAdmissibleContentMatch(item domain.CollectedEvidence, patterns []string, class domain.EvidenceMatchClass, symbol bool) (locatedEvidenceMatch, bool) {
	kind := domain.EvidenceFile
	if symbol {
		kind = domain.EvidenceSymbol
	}
	if item.Kind == domain.EvidenceDocumentation {
		kind = domain.EvidenceDocumentation
	}
	matches := locateRuleContentMatches(item, domain.CapabilityPattern{Kind: kind, Patterns: patterns}, class)
	if len(matches) == 0 {
		return locatedEvidenceMatch{}, false
	}
	return matches[0], true
}

// lexicalCodeLines replaces comments and quoted literals with spaces while
// preserving line boundaries and byte positions. It deliberately does not
// interpret macros, token pasting or declarations split across lines.
func lexicalCodeLines(content string) []string {
	lines := strings.Split(content, "\n")
	out := make([]string, len(lines))
	inBlockComment := false
	for lineIndex, raw := range lines {
		bytes := []byte(raw)
		clean := make([]byte, len(bytes))
		for i := range clean {
			clean[i] = ' '
		}
		for i := 0; i < len(bytes); {
			if inBlockComment {
				if i+1 < len(bytes) && bytes[i] == '*' && bytes[i+1] == '/' {
					inBlockComment = false
					i += 2
				} else {
					i++
				}
				continue
			}
			if i+1 < len(bytes) && bytes[i] == '/' && bytes[i+1] == '/' {
				break
			}
			if i+1 < len(bytes) && bytes[i] == '/' && bytes[i+1] == '*' {
				inBlockComment = true
				i += 2
				continue
			}
			if bytes[i] == '\'' || bytes[i] == '"' {
				quote := bytes[i]
				i++
				for i < len(bytes) {
					if bytes[i] == '\\' {
						i += 2
						continue
					}
					if bytes[i] == quote {
						i++
						break
					}
					i++
				}
				continue
			}
			clean[i] = bytes[i]
			i++
		}
		out[lineIndex] = string(clean)
	}
	return out
}

func exactLexicalPatternMatch(line, pattern string) bool {
	line = strings.ToLower(strings.Join(strings.Fields(line), " "))
	pattern = strings.ToLower(strings.Join(strings.Fields(strings.TrimSpace(pattern)), " "))
	if line == "" || pattern == "" {
		return false
	}
	if lexicalSubstringWithBoundaries(line, pattern) {
		return true
	}
	// Preserve the legacy ability to match a multiword catalog term against a
	// CamelCase identifier, while retaining whole-identifier boundaries.
	if strings.Contains(pattern, " ") {
		joined := strings.ReplaceAll(pattern, " ", "")
		return strings.Contains(strings.ReplaceAll(line, " ", ""), joined)
	}
	return false
}

func lexicalSubstringWithBoundaries(line, pattern string) bool {
	for start := 0; ; {
		position := strings.Index(line[start:], pattern)
		if position < 0 {
			return false
		}
		position += start
		end := position + len(pattern)
		leftOK := !isIdentifierByte(pattern[0]) || position == 0 || !isIdentifierByte(line[position-1])
		rightOK := !isIdentifierByte(pattern[len(pattern)-1]) || end == len(line) || !isIdentifierByte(line[end])
		if leftOK && rightOK {
			return true
		}
		start = position + 1
		if start >= len(line) {
			return false
		}
	}
}

func isIdentifierByte(value byte) bool {
	return value == '_' || value >= 'a' && value <= 'z' || value >= 'A' && value <= 'Z' || value >= '0' && value <= '9'
}

func supportedSymbolOccurrence(line, pattern string, test bool) bool {
	compact := strings.Join(strings.Fields(line), " ")
	if strings.HasPrefix(strings.TrimSpace(compact), "#") {
		return false
	}
	if test {
		normalized := normalizeEvidenceText(compact)
		return strings.HasPrefix(normalized, "func test") || strings.HasPrefix(normalized, "def test") ||
			strings.HasPrefix(normalized, "fn test") || strings.HasPrefix(normalized, "test ") || strings.HasPrefix(normalized, "it ")
	}
	if _, ok := declaredSymbol(compact); ok {
		return true
	}
	// Some catalog symbols are deliberately operator-rich code idioms rather
	// than a single declaration or call (for example, a self-assignment guard).
	// The caller has already established an exact lexical match on comment- and
	// literal-free code, so this branch only classifies the declared pattern.
	if supportedCompoundCodeExpression(pattern) {
		return true
	}
	identifier := symbolForPattern(pattern)
	if identifier == "" || !exactLexicalPatternMatch(compact, identifier) {
		return false
	}
	searchCompact := strings.ToLower(compact)
	searchIdentifier := strings.ToLower(identifier)
	for start := 0; ; {
		position := strings.Index(searchCompact[start:], searchIdentifier)
		if position < 0 {
			break
		}
		position += start
		end := position + len(searchIdentifier)
		if (position == 0 || !isIdentifierByte(searchCompact[position-1])) && (end == len(searchCompact) || !isIdentifierByte(searchCompact[end])) {
			rest := strings.TrimSpace(compact[end:])
			if strings.HasPrefix(rest, "(") || strings.HasPrefix(rest, "<") {
				return true
			}
			prefix := normalizeEvidenceText(compact[:position])
			for _, keyword := range []string{"func", "type", "class", "struct", "def", "fn"} {
				if phraseMatch(prefix, keyword) {
					return true
				}
			}
		}
		start = position + 1
	}
	return false
}

func supportedCompoundCodeExpression(pattern string) bool {
	if strings.ContainsAny(pattern, "\r\n") {
		return false
	}
	pattern = strings.TrimSpace(pattern)
	if pattern == "" {
		return false
	}
	identifiers := 0
	for index := 0; index < len(pattern); {
		if !isIdentifierByte(pattern[index]) {
			index++
			continue
		}
		identifiers++
		for index < len(pattern) && isIdentifierByte(pattern[index]) {
			index++
		}
	}
	if identifiers < 2 {
		return false
	}
	for _, operator := range []string{"==", "!=", "<=", ">=", "&&", "||", "->"} {
		if strings.Contains(pattern, operator) {
			return true
		}
	}
	for index := 0; index < len(pattern); index++ {
		switch pattern[index] {
		case '=', '%', '+', '*', '/', '&', '|', '^', '<', '>':
			return true
		case '-':
			leftIdentifier := index > 0 && isIdentifierByte(pattern[index-1])
			rightIdentifier := index+1 < len(pattern) && isIdentifierByte(pattern[index+1])
			if !leftIdentifier || !rightIdentifier {
				return true
			}
		}
	}
	return false
}

func declaredOrMatchedSymbol(line, pattern string) string {
	if symbol, ok := declaredSymbol(line); ok {
		return symbol
	}
	identifier := symbolForPattern(pattern)
	lowerLine, lowerIdentifier := strings.ToLower(line), strings.ToLower(identifier)
	if position := strings.Index(lowerLine, lowerIdentifier); position >= 0 {
		return line[position : position+len(identifier)]
	}
	return identifier
}

func declaredSymbol(line string) (string, bool) {
	fields := strings.Fields(strings.TrimSpace(line))
	for index, field := range fields {
		keyword := strings.Trim(field, "(){}:")
		if keyword != "func" && keyword != "type" && keyword != "class" && keyword != "struct" && keyword != "def" && keyword != "fn" && keyword != "test" && keyword != "it" {
			continue
		}
		for candidate := index + 1; candidate < len(fields); candidate++ {
			name := strings.Trim(fields[candidate], "(){}:,[<")
			if name == "" || strings.HasPrefix(name, "(") {
				continue
			}
			if cut := strings.IndexAny(name, "([<{:"); cut >= 0 {
				name = name[:cut]
			}
			if name != "" {
				return name, true
			}
		}
	}
	return "", false
}

func symbolForPattern(pattern string) string {
	pattern = strings.TrimSpace(pattern)
	if fields := strings.Fields(pattern); len(fields) > 1 {
		joined := strings.Join(fields, "")
		for index := range joined {
			if !isIdentifierByte(joined[index]) {
				joined = ""
				break
			}
		}
		if joined != "" {
			return joined
		}
	}
	start := 0
	for start < len(pattern) && !isIdentifierByte(pattern[start]) {
		start++
	}
	end := start
	for end < len(pattern) && isIdentifierByte(pattern[end]) {
		end++
	}
	if start == end {
		return ""
	}
	return pattern[start:end]
}
