/**
 * Crystalline Lineage
 * @prompt 00_nucleo/prompts/02_shell/cli/insight_directed_review.md
 * @layer L2
 * @updated 2026-11-16
 */
package cli

import (
	"bateia/01_core/domain"
	"bateia/01_core/usecase"
	"context"
	"fmt"
	"io"
	"strings"
)

func runInsightDirectedReview(args []string, stdout io.Writer) error {
	path := ""
	for i := 0; i < len(args); i++ {
		key, value, equal := strings.Cut(args[i], "=")
		if key != "--input" || path != "" {
			return fmt.Errorf("review exige somente --input único")
		}
		if !equal {
			i++
			if i == len(args) || strings.HasPrefix(args[i], "--") {
				return fmt.Errorf("review exige --input com valor")
			}
			value = args[i]
		}
		if strings.TrimSpace(value) == "" {
			return fmt.Errorf("review exige --input com valor")
		}
		path = value
	}
	if path == "" {
		return fmt.Errorf("review exige --input")
	}
	raw, err := commandHost().ReadBounded(path, domain.ReviewMaxInputBytes)
	if err != nil {
		return fmt.Errorf("entrada review indisponível")
	}
	req, err := domain.DecodeDirectedReviewRequest(raw)
	if err != nil {
		return fmt.Errorf("entrada review inválida: %w", err)
	}
	report, err := usecase.ApplyInsightDirectedReview(context.Background(), req)
	if err != nil {
		return fmt.Errorf("revisão rejeitada: %w", err)
	}
	b, err := domain.ReviewJSONReport(report)
	if err != nil {
		return err
	}
	if err = rejectSerializedSecrets(b); err != nil {
		return err
	}
	if stdout == nil {
		return fmt.Errorf("stdout review indisponível")
	}
	n, err := stdout.Write(b)
	if err == nil && n != len(b) {
		return io.ErrShortWrite
	}
	return err
}
