/**
 * Crystalline Lineage
 * @prompt 00_nucleo/prompts/lab/bancada/insights/local-selection-pilot/bridge/main.md
 * @layer lab
 * @updated 2026-11-16
 */
// Lab-only bridge: productive admission and baseline are delegated to ExploreInsights.
package main

import (
	"bateia/01_core/domain"
	"bateia/01_core/usecase"
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"io"
	"math"
	"os"
	"sort"
	"strconv"
	"strings"
	"unicode"
	"unicode/utf8"
)

type span struct {
	Repository string `json:"repository"`
	Commit     string `json:"commit"`
	Path       string `json:"path"`
	StartLine  int    `json:"start_line"`
	EndLine    int    `json:"end_line"`
}
type input struct {
	LocalPolicy string                           `json:"local_policy"`
	Ranking     string                           `json:"ranking"`
	Mode        string                           `json:"mode"`
	Request     domain.InsightExplorationRequest `json:"request"`
	Spans       []span                           `json:"spans"`
}
type result struct {
	LocalPolicy           string                      `json:"local_policy"`
	DocumentCount         int                         `json:"document_count"`
	TermDocumentFrequency map[string]int              `json:"term_document_frequency"`
	TermWeights           map[string]int64            `json:"term_weights"`
	WeightScale           int64                       `json:"weight_scale"`
	WeightedScores        map[string]int64            `json:"weighted_scores"`
	AllCards              []domain.InsightReadingCard `json:"all_cards"`
	LocalCards            []domain.InsightReadingCard `json:"local_cards"`
	GlobalOrder           []domain.InsightReadingCard `json:"global_order"`
	Cards                 []domain.InsightReadingCard `json:"cards"`
	QuestionTerms         []string                    `json:"question_terms"`
	FamiliarApproaches    []string                    `json:"familiar_approaches"`
	Method                string                      `json:"method"`
}
type identity struct{ repository, commit, path string }
type sourceItem struct {
	ref  domain.CommitRef
	item domain.CollectedEvidence
}

func digest(value string) string { h := sha256.Sum256([]byte(value)); return hex.EncodeToString(h[:]) }
func lines(value string) []string {
	if value == "" {
		return nil
	}
	return strings.Split(strings.TrimSuffix(value, "\n"), "\n")
}
func readable(item domain.CollectedEvidence) bool {
	switch item.Kind {
	case domain.EvidenceFile, domain.EvidenceSymbol, domain.EvidenceDocumentation, domain.EvidenceTest, domain.EvidenceTestImplementation, domain.EvidenceExample:
	default:
		return false
	}
	if !utf8.ValidString(item.Content) {
		return false
	}
	for _, r := range item.Content {
		if unicode.IsControl(r) && r != '\n' && r != '\r' && r != '\t' {
			return false
		}
	}
	return true
}
func greater(a, b [5]int) bool {
	for i := range a {
		if a[i] != b[i] {
			return a[i] > b[i]
		}
	}
	return false
}
func localScore(c domain.InsightReadingCard) [5]int {
	return [5]int{len(c.MatchedQuestionTerms), -len(c.FamiliarSubstringMatches), c.DistinctExcerptWords}
}
func makeCard(s span, item sourceItem, terms, familiar []string) domain.InsightReadingCard {
	excerpt := strings.Join(lines(item.item.Content)[s.StartLine-1:s.EndLine], "\n")
	card := domain.InsightReadingCard{
		Source: domain.ImmutableCandidateRef{Repository: s.Repository, Commit: s.Commit}, Kind: item.item.Kind, Origin: "UNINTERPRETED_EXCERPT",
		Reference:            domain.LocatedInsightReference{InsightObservationReference: domain.InsightObservationReference{Path: s.Path, ContentHash: "sha256:" + digest(item.item.Content), StartLine: s.StartLine, EndLine: s.EndLine}, Excerpt: excerpt},
		MatchedQuestionTerms: []string{}, FamiliarSubstringMatches: []string{}, SelectionReasons: []string{},
	}
	words := map[string]bool{}
	for _, word := range strings.FieldsFunc(strings.ToLower(excerpt), func(r rune) bool { return !unicode.IsLetter(r) && !unicode.IsDigit(r) }) {
		words[word] = true
	}
	for word := range words {
		if utf8.RuneCountInString(word) >= 3 {
			card.DistinctExcerptWords++
		}
	}
	for _, term := range terms {
		if words[term] {
			card.MatchedQuestionTerms = append(card.MatchedQuestionTerms, term)
		}
	}
	folded := strings.ToLower(strings.Join(strings.Fields(excerpt), " "))
	for _, value := range familiar {
		if strings.Contains(folded, strings.ToLower(value)) {
			card.FamiliarSubstringMatches = append(card.FamiliarSubstringMatches, value)
		}
	}
	encoded, _ := json.Marshal(s)
	card.ID = "pilot_" + digest(string(encoded))
	return card
}
func execute(in input) (result, error) {
	if in.Ranking == "" {
		in.Ranking = "diversity"
	}
	if in.Ranking != "diversity" {
		return result{}, fmt.Errorf("unknown ranking %q", in.Ranking)
	}
	if in.LocalPolicy == "" {
		in.LocalPolicy = "current"
	}
	if in.LocalPolicy != "current" && in.LocalPolicy != "idf" {
		return result{}, fmt.Errorf("unknown local_policy %q", in.LocalPolicy)
	}
	if in.Mode != "baseline" && in.Mode != "candidate" {
		return result{}, fmt.Errorf("unknown mode %q", in.Mode)
	}
	if in.Request.ReviewAlternatives || in.Request.AlgorithmIdeas {
		return result{}, fmt.Errorf("pilot supports default exploration only")
	}
	if len(in.Spans) > 65536 {
		return result{}, fmt.Errorf("too many spans")
	}
	report, err := usecase.ExploreInsights(context.Background(), in.Request)
	if err != nil {
		return result{}, err
	}
	out := result{Cards: report.Cards, QuestionTerms: report.QuestionTerms, FamiliarApproaches: report.FamiliarApproaches, Method: "current-windows", AllCards: []domain.InsightReadingCard{}, LocalCards: []domain.InsightReadingCard{}, GlobalOrder: []domain.InsightReadingCard{}}
	out.LocalPolicy = in.LocalPolicy
	out.TermDocumentFrequency = map[string]int{}
	out.TermWeights = map[string]int64{}
	out.WeightedScores = map[string]int64{}
	out.WeightScale = 1000000
	// Admission above verifies all bundles, including hashes and immutable identity.
	index := map[identity]sourceItem{}
	ordered := []identity{}
	bundles := append([]domain.EvidenceBundle{}, in.Request.Bundles...)
	sort.Slice(bundles, func(i, j int) bool { return bundles[i].Repository.Key() < bundles[j].Repository.Key() })
	for _, bundle := range bundles {
		items := append([]domain.CollectedEvidence{}, bundle.Items...)
		sort.Slice(items, func(i, j int) bool { return items[i].Path < items[j].Path })
		for _, item := range items {
			key := identity{bundle.Repository.Owner + "/" + bundle.Repository.Repo, bundle.Repository.Commit, item.Path}
			index[key] = sourceItem{bundle.Repository, item}
			ordered = append(ordered, key)
		}
	}
	// Document frequency is measured over readable source documents, never spans,
	// metadata, occurrences or evaluation targets. Short words belong to this set.
	for _, key := range ordered {
		item := index[key].item
		if !readable(item) {
			continue
		}
		ls := lines(item.Content)
		text := strings.Join(ls[:min(len(ls), 1024)], "\n")
		words := map[string]bool{}
		for _, word := range strings.FieldsFunc(strings.ToLower(text), func(r rune) bool { return !unicode.IsLetter(r) && !unicode.IsDigit(r) }) {
			words[word] = true
		}
		if len(words) == 0 {
			continue
		}
		out.DocumentCount++
		for _, term := range report.QuestionTerms {
			if words[term] {
				out.TermDocumentFrequency[term]++
			}
		}
	}
	for _, term := range report.QuestionTerms {
		df := out.TermDocumentFrequency[term]
		out.TermDocumentFrequency[term] = df
		out.TermWeights[term] = int64(math.Floor(1000000*(1+math.Log(float64(out.DocumentCount+1)/float64(df+1))) + 0.5))
	}
	spansByFile := map[identity][]span{}
	seenSpans := map[span]bool{}
	for _, s := range in.Spans {
		key := identity{s.Repository, s.Commit, s.Path}
		entry, ok := index[key]
		if !ok || !readable(entry.item) {
			return result{}, fmt.Errorf("span references absent or unreadable item: %+v", s)
		}
		contentLines := lines(entry.item.Content)
		if s.StartLine < 1 || s.EndLine < s.StartLine || s.EndLine > min(len(contentLines), 1024) || s.EndLine-s.StartLine+1 > 16 {
			return result{}, fmt.Errorf("span exceeds line bounds: %+v", s)
		}
		if len(strings.Join(contentLines[s.StartLine-1:s.EndLine], "\n")) > 2048 {
			return result{}, fmt.Errorf("span exceeds byte bounds: %+v", s)
		}
		if !seenSpans[s] {
			spansByFile[key] = append(spansByFile[key], s)
			seenSpans[s] = true
		}
	}
	if in.Mode == "baseline" {
		return out, nil
	}
	out.Method = "local-selection-pilot-" + in.LocalPolicy
	candidates := []domain.InsightReadingCard{}
	for _, key := range ordered {
		spans := spansByFile[key]
		sort.Slice(spans, func(i, j int) bool {
			if spans[i].StartLine != spans[j].StartLine {
				return spans[i].StartLine < spans[j].StartLine
			}
			return spans[i].EndLine < spans[j].EndLine
		})
		best := domain.InsightReadingCard{}
		for _, s := range spans {
			card := makeCard(s, index[key], report.QuestionTerms, report.FamiliarApproaches)
			out.AllCards = append(out.AllCards, card)
			var weighted int64
			for _, term := range card.MatchedQuestionTerms {
				weighted += out.TermWeights[term]
			}
			out.WeightedScores[card.ID] = weighted
			better := greater(localScore(card), localScore(best))
			if in.LocalPolicy == "idf" && weighted != out.WeightedScores[best.ID] {
				better = weighted > out.WeightedScores[best.ID]
			}
			if best.ID == "" || better {
				best = card
			}
		}
		if best.ID != "" {
			candidates = append(candidates, best)
		}
	}
	out.LocalCards = append(out.LocalCards, candidates...)
	out.Cards = []domain.InsightReadingCard{}
	limit := in.Request.MaxPassages
	if limit == 0 {
		limit = 8
	}
	repositories, kinds, excerpts := map[string]bool{}, map[domain.EvidenceKind]bool{}, map[string]bool{}
	for {
		best := -1
		bestScore := [5]int{}
		for i, c := range candidates {
			if excerpts[digest(c.Reference.Excerpt)] {
				continue
			}
			score := [5]int{0, 0, len(c.MatchedQuestionTerms), -len(c.FamiliarSubstringMatches), c.DistinctExcerptWords}
			if in.Ranking == "diversity" && !repositories[strings.ToLower(c.Source.Repository)] {
				score[0] = 1
			}
			if in.Ranking == "diversity" && !kinds[c.Kind] {
				score[1] = 1
			}

			if best < 0 || greater(score, bestScore) {
				best = i
				bestScore = score
			}
		}
		if best < 0 {
			break
		}
		c := candidates[best]
		if in.Ranking == "diversity" && bestScore[0] > 0 {
			c.SelectionReasons = append(c.SelectionReasons, "NEW_REPOSITORY")
		}
		if in.Ranking == "diversity" && bestScore[1] > 0 {
			c.SelectionReasons = append(c.SelectionReasons, "NEW_EVIDENCE_KIND")
		}
		if len(c.MatchedQuestionTerms) > 0 {
			c.SelectionReasons = append(c.SelectionReasons, "LITERAL_QUESTION_TERM_MATCH")
		} else {
			c.SelectionReasons = append(c.SelectionReasons, "NO_QUESTION_TERM_MATCH")
		}
		repositories[strings.ToLower(c.Source.Repository)] = true
		kinds[c.Kind] = true
		excerpts[digest(c.Reference.Excerpt)] = true
		out.GlobalOrder = append(out.GlobalOrder, c)
		if len(out.Cards) < limit {
			out.Cards = append(out.Cards, c)
		}
	}
	return out, nil
}

// encoding/json replaces isolated surrogate escapes; reject those before decoding
// so an invalid item cannot silently become a different UTF-8 source.
func validUnicodeEscapes(raw []byte) bool {
	for i := 0; i < len(raw); i++ {
		if raw[i] != '\\' {
			continue
		}
		i++
		if i >= len(raw) {
			return false
		}
		if raw[i] != 'u' {
			continue
		}
		if i+4 >= len(raw) {
			return false
		}
		value, err := strconv.ParseUint(string(raw[i+1:i+5]), 16, 16)
		if err != nil {
			return false
		}
		i += 4
		if value >= 0xDC00 && value <= 0xDFFF {
			return false
		}
		if value < 0xD800 || value > 0xDBFF {
			continue
		}
		if i+6 >= len(raw) || raw[i+1] != '\\' || raw[i+2] != 'u' {
			return false
		}
		low, err := strconv.ParseUint(string(raw[i+3:i+7]), 16, 16)
		if err != nil || low < 0xDC00 || low > 0xDFFF {
			return false
		}
		i += 6
	}
	return true
}

func run() error {
	raw, err := io.ReadAll(io.LimitReader(os.Stdin, (16<<20)+1))
	if err != nil {
		return err
	}
	if len(raw) > 16<<20 {
		return fmt.Errorf("input exceeds 16 MiB")
	}
	if !utf8.Valid(raw) || !validUnicodeEscapes(raw) {
		return fmt.Errorf("input is not UTF-8")
	}
	decoder := json.NewDecoder(bytes.NewReader(raw))
	decoder.DisallowUnknownFields()
	var in input
	if err = decoder.Decode(&in); err != nil {
		return err
	}
	var extra any
	if err = decoder.Decode(&extra); err != io.EOF {
		return fmt.Errorf("expected a single JSON input")
	}
	out, err := execute(in)
	if err != nil {
		return err
	}
	encoded, err := json.Marshal(out)
	if err != nil {
		return err
	}
	_, err = os.Stdout.Write(append(encoded, '\n'))
	return err
}
func main() {
	if err := run(); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
