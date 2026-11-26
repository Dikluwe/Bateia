/**
 * Crystalline Lineage
 * @prompt 00_nucleo/prompts/02_shell/cli/insight_directed_context.md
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

func runInsightDirectedContext(args []string, stdout io.Writer) error {
	input := ""
	for i := 0; i < len(args); i++ {
		key, value, equal := strings.Cut(args[i], "=")
		if key != "--input" || input != "" {
			return fmt.Errorf("deepen exige somente --input único")
		}
		if !equal {
			i++
			if i >= len(args) || strings.HasPrefix(args[i], "--") {
				return fmt.Errorf("deepen exige --input com valor")
			}
			value = args[i]
		}
		if strings.TrimSpace(value) == "" {
			return fmt.Errorf("deepen exige --input com valor")
		}
		input = value
	}
	if input == "" {
		return fmt.Errorf("deepen exige --input")
	}
	data, err := commandHost().ReadBounded(input, domain.DirectedMaxInputBytes)
	if err != nil {
		return fmt.Errorf("entrada deepen indisponível")
	}
	request, err := domain.DecodeDirectedRequest(data)
	if err != nil {
		return fmt.Errorf("entrada deepen inválida: %w", err)
	}
	report, err := usecase.DeepenInsightContext(context.Background(), request)
	if err != nil {
		return fmt.Errorf("aprofundamento rejeitado: %w", err)
	}
	encoded, err := domain.DirectedJSONReport(report)
	if err != nil {
		return err
	}
	if err = rejectSerializedSecrets(encoded); err != nil {
		return err
	}
	if stdout == nil {
		return fmt.Errorf("stdout deepen indisponível")
	}
	n, err := stdout.Write(encoded)
	if err == nil && n != len(encoded) {
		return io.ErrShortWrite
	}
	return err
}
