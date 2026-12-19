/**
 * Crystalline Lineage
 * @prompt 00_nucleo/prompts/01_core/usecase/evidence_attributes.md
 * @layer L1
 * @updated 2026-12-18
 */

package usecase

import (
	"encoding/json"
	"fmt"
	"sort"
	"strings"
	"time"

	"bateia/01_core/domain"
)

func assessConstraint(c string, b domain.EvidenceBundle) domain.CapabilityEvidence {
	n := normalizeEvidenceText(c)
	if strings.Contains(n, "local") || strings.Contains(n, "offline") {
		o := assessOperation(b)
		return capabilityResult(c, o.LocalStatus, o.Sources, maxStrength(o.Sources), "restrição operacional avaliada por regras locais")
	}
	return capabilityResult(c, domain.EvidenceInconclusive, nil, 0, "restrição sem regra determinística específica")
}
func assessNonGoal(nonGoal string, b domain.EvidenceBundle) domain.CapabilityEvidence {
	var sources []domain.EvidenceSource
	for _, item := range b.Items {
		for _, line := range strings.Split(item.Content, "\n") {
			if !phraseMatch(normalizeEvidenceText(line), normalizeEvidenceText(nonGoal)) {
				continue
			}
			// A mention (including a negated one) is not proof of prohibited behavior.
			sources = append(sources, sourceFromItem(item, item.Kind, "non-goal-mention", supportingStrength(item.Kind, item.Path), truncateSnippet(line)))
		}
	}
	sources = dedupeSources(sources)
	if len(sources) > 0 {
		return capabilityResult(nonGoal, domain.EvidenceInconclusive, sources, maxStrength(sources), "menção ao não objetivo, possivelmente negada; verificar comportamento antes de concluir conflito")
	}
	if !bundleConclusive(b) {
		return capabilityResult(nonGoal, domain.EvidenceInconclusive, nil, 0, "coleta incompleta")
	}
	return capabilityResult(nonGoal, domain.EvidenceAbsent, nil, 0, "non-goal não observado no escopo coletado")
}

// Only root license documents establish repository-wide authority. Nested licenses
// need a scope model before they can be used for the whole project's adoption gate.
func authoritativeLicensePath(path string) bool {
	p := strings.ToLower(slashPath(path))
	if strings.Contains(p, "/") {
		return false
	}
	switch p {
	case "license", "license.txt", "license.md", "license.rst", "copying", "copying.txt", "copying.md":
		return true
	}
	return false
}

func assessLicense(b domain.EvidenceBundle) domain.LicenseAssessment {
	if !b.Complete || len(b.Failures) > 0 {
		return domain.LicenseAssessment{Status: domain.EvidenceInconclusive, Caveat: "coleta incompleta"}
	}
	var roots []domain.CollectedEvidence
	for _, i := range b.Items {
		// Inventory authority is path-based. A caller-supplied Kind must not
		// hide another root document from the ambiguity check.
		if authoritativeLicensePath(i.Path) {
			roots = append(roots, i)
		}
	}
	if len(roots) != 1 {
		return domain.LicenseAssessment{Status: domain.EvidenceInconclusive, Caveat: "licença ausente ou múltiplos documentos raiz; revisão de escopo necessária"}
	}
	i := roots[0]
	if i.Kind != domain.EvidenceLicense {
		return domain.LicenseAssessment{Status: domain.EvidenceInconclusive, Caveat: "classificação do documento raiz de licença incoerente"}
	}
	id := recognizedLicenseText(i.Content)
	s := sourceFromItem(i, domain.EvidenceLicense, "license-full-text", .7, firstLine(i.Content, []string{"license", "copyright", "permission"}))
	if id != "" {
		return domain.LicenseAssessment{Status: domain.EvidenceProven, Identifier: id, RecognitionBasis: "FULL_TEXT_TEMPLATE", Sources: []domain.EvidenceSource{s}, Caveat: "texto MIT completo reconhecido; compatibilidade, titularidade e escopo jurídico não inferidos"}
	}
	return domain.LicenseAssessment{Status: domain.EvidenceInconclusive, RecognitionBasis: "UNVERIFIED_TEXT", DetectedIdentifiers: detectedLicenseMarkers(i.Content), Sources: []domain.EvidenceSource{s}, Caveat: "marcadores são consultivos; texto incompleto, alterado ou licença sem verificador de texto completo"}
}
func allMarkers(content string, markers []string) bool {
	for _, marker := range markers {
		if !strings.Contains(content, marker) {
			return false
		}
	}
	return true
}
func assessMaintenance(b domain.EvidenceBundle) domain.MaintenanceAssessment {
	type maintenanceMetadata struct {
		candidate domain.RepositoryCandidate
		source    domain.EvidenceSource
	}
	recordsByKey := map[string]maintenanceMetadata{}
	var sources []domain.EvidenceSource
	var endedSources []domain.EvidenceSource
	malformed := false
	for _, i := range b.Items {
		normalized := normalizeEvidenceText(i.Content)
		if strings.Contains(normalized, "no longer maintained") || strings.Contains(normalized, "unmaintained") || strings.Contains(normalized, "maintenance ended") {
			endedSources = append(endedSources, sourceFromItem(i, i.Kind, "maintenance-ended", .7, firstLine(i.Content, []string{"maintained", "unmaintained"})))
		}
		if i.Kind != domain.EvidenceRepository {
			continue
		}
		source := sourceFromItem(i, domain.EvidenceRepository, "repository-maintenance", .7, "metadados imutáveis da coleta")
		sources = append(sources, source)
		var candidate domain.RepositoryCandidate
		if json.Unmarshal([]byte(i.Content), &candidate) != nil {
			malformed = true
			continue
		}
		key := maintenanceMetadataKey(candidate, i.Ref)
		recordsByKey[key] = maintenanceMetadata{candidate: candidate, source: source}
	}
	if len(endedSources) > 0 {
		return domain.MaintenanceAssessment{Status: domain.EvidenceConflict, Sources: canonicalMaintenanceSources(endedSources), Warnings: []string{"manutenção declarada como encerrada"}}
	}
	sources = canonicalMaintenanceSources(sources)
	if malformed {
		return domain.MaintenanceAssessment{Status: domain.EvidenceInconclusive, Sources: sources, Warnings: []string{"metadados de repositório inválidos"}}
	}
	keys := make([]string, 0, len(recordsByKey))
	for key := range recordsByKey {
		keys = append(keys, key)
	}
	sort.Strings(keys)
	if len(keys) == 0 {
		return domain.MaintenanceAssessment{Status: domain.EvidenceInconclusive, Sources: sources, Warnings: []string{"metadados temporais não disponíveis no bundle"}}
	}
	if len(keys) > 1 {
		return domain.MaintenanceAssessment{Status: domain.EvidenceConflict, Sources: sources, Warnings: []string{"metadados de manutenção conflitantes"}}
	}
	metadata := recordsByKey[keys[0]]
	candidate := metadata.candidate
	if mutableIdeaRunCommit(b.Repository.Commit) || mutableIdeaRunCommit(metadata.source.Ref.Commit) || mutableIdeaRunCommit(candidate.CommitID) {
		return domain.MaintenanceAssessment{Status: domain.EvidenceInconclusive, Sources: sources, Warnings: []string{"identidade de manutenção não está em commit imutável"}}
	}
	if candidate.CommitID != b.Repository.Commit || metadata.source.Ref != b.Repository {
		return domain.MaintenanceAssessment{Status: domain.EvidenceConflict, Sources: sources, Warnings: []string{"metadados pertencem a commit divergente"}}
	}
	if ideaRunRepositoryKey(candidate.Owner, candidate.Repo) != ideaRunRepositoryKey(b.Repository.Owner, b.Repository.Repo) {
		return domain.MaintenanceAssessment{Status: domain.EvidenceConflict, Sources: sources, Warnings: []string{"metadados pertencem a repositório divergente"}}
	}
	if candidate.Archived {
		return domain.MaintenanceAssessment{Status: domain.EvidenceConflict, Archived: true, Sources: sources, Warnings: []string{"repositório arquivado"}}
	}
	if !b.Complete || len(b.Failures) > 0 {
		return domain.MaintenanceAssessment{Status: domain.EvidenceInconclusive, Sources: sources, Warnings: []string{"coleta incompleta"}}
	}
	if candidate.UpdatedAt.IsZero() || candidate.ConsultadoEm.IsZero() {
		return domain.MaintenanceAssessment{Status: domain.EvidenceInconclusive, Sources: sources, Warnings: []string{"metadados temporais incompletos"}}
	}
	if candidate.UpdatedAt.After(candidate.ConsultadoEm) {
		return domain.MaintenanceAssessment{Status: domain.EvidenceInconclusive, Sources: sources, Warnings: []string{"updated_at posterior ao instante de consulta"}}
	}
	age := candidate.ConsultadoEm.Sub(candidate.UpdatedAt)
	warning := "atividade observada em " + candidate.UpdatedAt.UTC().Format("2006-01-02")
	if age <= 365*24*time.Hour {
		return domain.MaintenanceAssessment{Status: domain.EvidenceProven, Sources: sources, Warnings: []string{warning}}
	}
	return domain.MaintenanceAssessment{Status: domain.EvidencePartial, Sources: sources, Warnings: []string{warning, "atividade anterior à janela de 365 dias"}}
}

func maintenanceMetadataKey(candidate domain.RepositoryCandidate, ref domain.CommitRef) string {
	return strings.Join([]string{
		ideaRunRepositoryKey(ref.Owner, ref.Repo),
		ref.Commit,
		ideaRunRepositoryKey(candidate.Owner, candidate.Repo),
		candidate.CommitID,
		fmt.Sprintf("%t", candidate.Archived),
		candidate.UpdatedAt.UTC().Format(time.RFC3339Nano),
		candidate.ConsultadoEm.UTC().Format(time.RFC3339Nano),
	}, "\x00")
}

func canonicalMaintenanceSources(sources []domain.EvidenceSource) []domain.EvidenceSource {
	byKey := map[string]domain.EvidenceSource{}
	for _, source := range sources {
		encoded, _ := json.Marshal(source)
		byKey[string(encoded)] = source
	}
	keys := make([]string, 0, len(byKey))
	for key := range byKey {
		keys = append(keys, key)
	}
	sort.Strings(keys)
	out := make([]domain.EvidenceSource, 0, len(keys))
	for _, key := range keys {
		out = append(out, byKey[key])
	}
	return out
}
func assessOperation(b domain.EvidenceBundle) domain.OperationAssessment {
	var sources []domain.EvidenceSource
	var localSources []domain.EvidenceSource
	var negativeLocalSources []domain.EvidenceSource
	requirementSet := map[string]bool{}
	for _, item := range b.Items {
		for lineNumber, raw := range strings.Split(item.Content, "\n") {
			line := normalizeEvidenceText(raw)
			if negativeLocalOperation(line) {
				source := sourceFromItem(item, item.Kind, "local-operation-negative", .5, truncateSnippet(raw))
				source.Line = lineNumber + 1
				negativeLocalSources = append(negativeLocalSources, source)
			} else if matchesAny(line, []string{"run locally", "local execution", "works offline", "offline mode"}) {
				source := sourceFromItem(item, item.Kind, "local-operation", .5, truncateSnippet(raw))
				source.Line = lineNumber + 1
				localSources = append(localSources, source)
			}
			if matchesExternalCodeTransfer(line) {
				source := sourceFromItem(item, item.Kind, "external-code-upload", .7, truncateSnippet(raw))
				source.Line = lineNumber + 1
				sources = append(sources, source)
			}
		}
		normalized := normalizeEvidenceText(item.Content)
		if strings.Contains(normalized, "api token") || strings.Contains(normalized, "api key") {
			requirementSet["token ou chave de API"] = true
		}
		if strings.Contains(normalized, "postgres") || strings.Contains(normalized, "mysql") || strings.Contains(normalized, "mongodb") {
			requirementSet["banco de dados"] = true
		}
		if item.Kind == domain.EvidenceManifest {
			requirementSet["runtime declarado em manifesto"] = true
		}

	}
	if len(negativeLocalSources) > 0 {
		return domain.OperationAssessment{LocalStatus: domain.EvidenceConflict, Sources: dedupeSources(negativeLocalSources), Requirements: sortedRequirements(requirementSet)}
	}
	if len(sources) > 0 {
		requirementSet["serviço externo ou envio de código"] = true
		return domain.OperationAssessment{LocalStatus: domain.EvidenceConflict, Sources: sources, Requirements: sortedRequirements(requirementSet)}
	}
	if !b.Complete || len(b.Failures) > 0 {
		return domain.OperationAssessment{LocalStatus: domain.EvidenceInconclusive}
	}
	if len(localSources) > 0 {
		return domain.OperationAssessment{LocalStatus: domain.EvidencePartial, Sources: dedupeSources(localSources), Requirements: sortedRequirements(requirementSet)}
	}
	return domain.OperationAssessment{LocalStatus: domain.EvidenceInconclusive, Requirements: sortedRequirements(requirementSet)}
}

func sortedRequirements(set map[string]bool) []string {
	out := make([]string, 0, len(set))
	for value := range set {
		out = append(out, value)
	}
	sort.Strings(out)
	return out
}

func matchesExternalCodeTransfer(line string) bool {
	transfer := strings.Contains(line, "upload") || strings.Contains(line, "send code") || strings.Contains(line, "sends code")
	code := strings.Contains(line, "repository") || strings.Contains(line, "source code") || strings.Contains(line, "codebase") || strings.Contains(line, "your code")
	destination := strings.Contains(line, " api") || strings.Contains(line, "cloud") || strings.Contains(line, "server") || strings.Contains(line, "service")
	return transfer && code && destination && !negatedExternalTransfer(line)
}
