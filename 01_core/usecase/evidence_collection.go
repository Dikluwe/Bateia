/**
 * Crystalline Lineage
 * @prompt 00_nucleo/prompts/01_core/usecase/evidence_collection.md
 * @layer L1
 * @updated 2026-12-18
 */

package usecase

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"sort"
	"strings"
	"unicode/utf8"

	"bateia/01_core/domain"
)

func CollectEvidence(ctx context.Context, plan domain.EvidenceExtractionPlan, provider domain.ContentProvider) (domain.EvidenceBundle, error) {
	return collectEvidence(ctx, plan, provider, false)
}

// collectEvidence keeps frozen recovery paths separate from general tree sampling.
func collectEvidence(ctx context.Context, plan domain.EvidenceExtractionPlan, provider domain.ContentProvider, frozen bool) (domain.EvidenceBundle, error) {
	if ctx == nil {
		return domain.EvidenceBundle{}, domain.ErrInvalidRunInput
	}
	if err := ctx.Err(); err != nil {
		return domain.EvidenceBundle{}, err
	}
	if err := validateEvidenceCollectionPlan(plan, false); err != nil {
		return domain.EvidenceBundle{}, err
	}
	if provider == nil {
		return domain.EvidenceBundle{}, fmt.Errorf("provedor de conteúdo não configurado")
	}
	resolving := plan.Repository.Commit == "" || strings.EqualFold(plan.Repository.Commit, "HEAD")
	if !resolving {
		plan.Candidate.CommitID = plan.Repository.Commit
	}
	metadata, metadataErr := provider.FetchRepoMetadata(ctx, plan.Candidate)
	if err := ctx.Err(); err != nil {
		return domain.EvidenceBundle{}, err
	}
	if errors.Is(metadataErr, domain.ErrIntegrity) {
		return domain.EvidenceBundle{}, domain.ErrIntegrity
	}
	if metadataErr == nil {
		if metadata.Owner != plan.Repository.Owner || metadata.Repo != plan.Repository.Repo {
			return domain.EvidenceBundle{}, domain.ErrIntegrity
		}
		if resolving {
			if metadata.CommitID == "" || strings.EqualFold(metadata.CommitID, "HEAD") {
				return domain.EvidenceBundle{}, fmt.Errorf("não foi possível resolver %s para commit imutável", plan.Repository.Key())
			}
			plan.Repository.Commit = metadata.CommitID
			plan.Decision.Repository = plan.Repository.Key()
		}
		metadata.CommitID = plan.Repository.Commit
		plan.Candidate = metadata
	} else if resolving {
		return domain.EvidenceBundle{}, fmt.Errorf("não foi possível resolver %s para commit imutável", plan.Repository.Key())
	}
	plan.RequirementQueries = cloneRequirementQueries(plan.RequirementQueries)
	sortRequirementQueries(plan.RequirementQueries)
	bundle := domain.EvidenceBundle{
		SchemaVersion: "1", Repository: plan.Repository, Plan: plan, Complete: true, TreeComplete: true,
		Items: []domain.CollectedEvidence{}, Targets: []domain.CollectionTargetResult{}, RequirementCoverage: []domain.RequirementCollectionCoverage{},
	}
	if metadata, err := json.Marshal(plan.Candidate); err == nil {
		content := string(metadata)
		if int64(len(content)) <= plan.Budget.TotalBytes {
			bundle.Items = append(bundle.Items, domain.CollectedEvidence{Kind: domain.EvidenceRepository, Ref: plan.Repository, Path: "@repository-metadata", Content: content, ContentHash: contentHash(content)})
			bundle.BytesRead += int64(len(content))
		} else {
			bundle.Complete = false
			bundle.Targets = append(bundle.Targets, domain.CollectionTargetResult{Target: domain.ExtractionTarget{Path: "@repository-metadata", Kind: domain.EvidenceRepository}, Status: domain.TargetSkippedBudget, Message: "metadados integrais excedem orçamento de bytes"})
		}
	}
	paths := make([]string, 0)
	kinds := map[string]domain.EvidenceKind{}
	targetByPath := map[string]domain.ExtractionTarget{}
	budgetOmitted := map[string]bool{}
	for _, target := range plan.Targets {
		if _, exists := targetByPath[target.Path]; exists {
			continue
		}
		targetByPath[target.Path] = target
		if pathDepth(target.Path) > plan.Budget.TreeDepth || !withinKindBudget(paths, kinds, target.Kind, plan.Budget) {
			budgetOmitted[target.Path] = true
			bundle.Complete = false
			bundle.Targets = append(bundle.Targets, domain.CollectionTargetResult{Target: target, Status: domain.TargetSkippedBudget, Message: "alvo explícito excede profundidade ou quantidade de arquivos"})
			continue
		}
		paths = append(paths, target.Path)
		kinds[target.Path] = target.Kind
	}
	selectedPaths := map[string]bool{}
	for _, path := range paths {
		selectedPaths[path] = true
	}
	implementationQuery := ""
	var requirementSelections []requirementPathSelection
	tree, err := provider.FetchTree(ctx, plan.Candidate)
	if contextErr := ctx.Err(); contextErr != nil {
		return domain.EvidenceBundle{}, contextErr
	}
	treeSizes := map[string]int64{}
	sizeConflicts := map[string]bool{}
	if err == nil {
		for _, node := range tree {
			if node.Type != "file" {
				continue
			}
			path := slashPath(strings.TrimPrefix(node.Path, "./"))
			if node.Size < 0 {
				sizeConflicts[path] = true
			}
			if node.Size > 0 {
				if treeSizes[path] > 0 && treeSizes[path] != node.Size {
					sizeConflicts[path] = true
				}
				treeSizes[path] = node.Size
			}
		}
	}
	if err != nil {
		bundle.Failures = append(bundle.Failures, domain.ExecutionFailure{Scope: plan.Repository.Key(), Stage: "tree", Message: err.Error()})
		bundle.Complete = false
		bundle.TreeComplete = false
		requirementSelections = buildRequirementPathSelections(nil, plan.RequirementQueries)
	} else {
		tree = canonicalEvidenceTree(tree)
		if frozen {
			for _, node := range tree {
				if depth := pathDepth(node.Path); depth > bundle.DepthReached {
					bundle.DepthReached = depth
				}
				if node.Type != "file" || (ignoredEvidencePath(node.Path) && !explicitEvidenceDirectory(node.Path, plan.Targets)) {
					continue
				}
				kind := classifyEvidencePath(node.Path)
				if kind == domain.EvidenceFile && !isCodePath(node.Path) {
					continue
				}
				if !selectedPaths[node.Path] {
					bundle.Complete = false
				}
			}
		} else {
			requirementSelections = buildRequirementPathSelections(tree, plan.RequirementQueries)
			reserveRequirementPaths(requirementSelections, plan.Budget, &paths, kinds, targetByPath, selectedPaths, budgetOmitted)
			tree = prioritizeEvidenceTree(tree, plan.Targets)
			if _, ok := provider.(domain.ImplementationSearcher); ok {
				requirements := []string{}
				for _, target := range plan.Targets {
					requirements = append(requirements, target.Capabilities...)
				}
				implementationQuery = strings.Join(uniqueNormalizedStrings(requirements), "\n")
				if err := ctx.Err(); err != nil {
					return domain.EvidenceBundle{}, err
				}
				retrieval := RetrieveImplementationEvidence(ctx, provider, plan.Candidate, implementationQuery)
				if err := ctx.Err(); err != nil {
					return domain.EvidenceBundle{}, err
				}
				bundle.ImplementationSearch = &retrieval
				rank := map[string]int{}
				for _, h := range retrieval.Hits {
					if _, ok := rank[h.Path]; !ok {
						rank[h.Path] = len(rank) + 1
					}
				}
				sort.SliceStable(tree, func(i, j int) bool {
					a, ao := rank[tree[i].Path]
					b, bo := rank[tree[j].Path]
					if ao != bo {
						return ao
					}
					if ao && bo {
						return a < b
					}
					return false
				})
			}
			for _, node := range tree {
				if depth := pathDepth(node.Path); depth > bundle.DepthReached {
					bundle.DepthReached = depth
				}
				if node.Type != "file" || (ignoredEvidencePath(node.Path) && !explicitEvidenceDirectory(node.Path, plan.Targets)) {
					continue
				}
				kind := classifyEvidencePath(node.Path)
				if kind == domain.EvidenceFile && !isCodePath(node.Path) {
					continue
				}
				if selectedPaths[node.Path] || budgetOmitted[node.Path] {
					continue
				}
				target := domain.ExtractionTarget{Path: node.Path, Kind: kind, Capabilities: capabilitiesForPath(node.Path, plan.Targets), Reason: "árvore limitada no commit resolvido"}
				if pathDepth(node.Path) > plan.Budget.TreeDepth || !withinKindBudget(paths, kinds, kind, plan.Budget) {
					budgetOmitted[node.Path] = true
					bundle.Complete = false
					bundle.Targets = append(bundle.Targets, domain.CollectionTargetResult{Target: target, Status: domain.TargetSkippedBudget, Message: "arquivo encontrado, não examinado: limite de profundidade ou quantidade de arquivos"})
					continue
				}
				paths = append(paths, node.Path)
				kinds[node.Path] = kind
				targetByPath[node.Path] = target
				selectedPaths[node.Path] = true
			}
		}
	}
	if err == nil {
		for _, selection := range requirementSelections {
			for _, path := range selection.candidates {
				if !selectedPaths[path] {
					bundle.Complete = false
				}
			}
		}
	}
	if err := ctx.Err(); err != nil {
		bundle.Complete = false
		return bundle, err
	}
	extracted := &domain.ExtractedRepository{Ref: plan.Repository, Files: []domain.ExtractedFile{}}
	err = nil
	if len(paths) > 0 {
		extracted, err = provider.ExtractRepoFiles(ctx, plan.Candidate, paths)
	}
	if contextErr := ctx.Err(); contextErr != nil {
		return domain.EvidenceBundle{}, contextErr
	}
	if errors.Is(err, domain.ErrIntegrity) {
		return domain.EvidenceBundle{}, domain.ErrIntegrity
	}
	if err == nil && (extracted == nil || extracted.Ref != plan.Repository) {
		return domain.EvidenceBundle{}, domain.ErrIntegrity
	}
	if err != nil {
		bundle.Failures = append(bundle.Failures, domain.ExecutionFailure{Scope: plan.Repository.Key(), Stage: "content", Message: err.Error()})
		bundle.Complete = false
		for _, path := range paths {
			bundle.Targets = append(bundle.Targets, domain.CollectionTargetResult{Target: targetByPath[path], Status: domain.TargetFailed, Message: err.Error()})
		}
		bundle.RequirementCoverage = finalizeRequirementCoverage(requirementSelections, bundle.TreeComplete, nil)
		return bundle, nil
	}
	if frozen {
		seenReturned := map[string]bool{}
		for _, file := range extracted.Files {
			path := slashPath(file.Path)
			if !selectedPaths[path] || seenReturned[path] {
				return domain.EvidenceBundle{}, domain.ErrIntegrity
			}
			seenReturned[path] = true
		}
	}
	filesByPath := map[string]domain.ExtractedFile{}
	for _, file := range extracted.Files {
		path := slashPath(file.Path)
		if _, exists := filesByPath[path]; !exists {
			file.Path = path
			filesByPath[path] = file
		}
	}
	extractionPaths := append([]string(nil), paths...)
	extraPaths := []string{}
	for path := range filesByPath {
		if !selectedPaths[path] && !budgetOmitted[path] {
			extraPaths = append(extraPaths, path)
		}
	}
	sort.Strings(extraPaths)
	quotaPaths := append([]string(nil), paths...)
	for _, path := range extraPaths {
		kind := classifyEvidencePath(path)
		if pathDepth(path) > plan.Budget.TreeDepth || !withinKindBudget(quotaPaths, kinds, kind, plan.Budget) {
			bundle.Complete = false
			bundle.Targets = append(bundle.Targets, domain.CollectionTargetResult{Target: domain.ExtractionTarget{Path: path, Kind: kind}, Status: domain.TargetSkippedBudget, Message: "resposta extra excede profundidade ou quantidade de arquivos"})
			continue
		}
		kinds[path] = kind
		quotaPaths = append(quotaPaths, path)
		extractionPaths = append(extractionPaths, path)
	}
	collectedPaths := map[string]int64{}
	fullyExamined := map[string]bool{}
	seenContent := map[string]bool{}
	outcomes := map[string]domain.CollectionTargetResult{}
	for _, path := range extractionPaths {
		file, ok := filesByPath[slashPath(path)]
		if !ok {
			continue
		}
		if sizeConflicts[path] || !validEvidenceFileSize(file, treeSizes[path]) {
			bundle.Complete = false
			message := "tamanho declarado diverge dos bytes brutos extraídos"
			outcomes[path] = domain.CollectionTargetResult{Status: domain.TargetFailed, Message: message}
			bundle.Failures = append(bundle.Failures, domain.ExecutionFailure{Scope: plan.Repository.Key(), Stage: "content_size", Message: message})
			continue
		}
		if !utf8.ValidString(file.Content) {
			bundle.Complete = false
			message := "conteúdo extraído não é UTF-8 válido"
			outcomes[path] = domain.CollectionTargetResult{Status: domain.TargetFailed, Message: message}
			bundle.Failures = append(bundle.Failures, domain.ExecutionFailure{Scope: plan.Repository.Key(), Stage: "content_encoding", Message: message})
			continue
		}
		content := file.Content
		remaining := plan.Budget.TotalBytes - bundle.BytesRead
		if remaining <= 0 {
			bundle.Complete = false
			outcomes[path] = domain.CollectionTargetResult{Status: domain.TargetSkippedBudget, Message: "saldo de bytes esgotado antes da admissão do arquivo"}
			continue
		}
		completeContent := true
		if int64(len(content)) > remaining {
			cut := int(remaining)
			for cut > 0 && !utf8.RuneStart(content[cut]) {
				cut--
			}
			content = content[:cut]
			bundle.Complete = false
			completeContent = false
			outcomes[path] = domain.CollectionTargetResult{Status: domain.TargetSkippedBudget, Message: "conteúdo truncado pelo orçamento de bytes"}
			if content == "" {
				continue
			}
		}
		hash := contentHash(content)
		if seenContent[hash] {
			fullyExamined[path] = completeContent
			collectedPaths[path] = 0
			continue
		}
		seenContent[hash] = true
		kind := kinds[path]
		if kind == "" {
			kind = classifyEvidencePath(path)
		}
		bundle.Items = append(bundle.Items, domain.CollectedEvidence{Kind: kind, Ref: plan.Repository, Path: path, Content: content, ContentHash: hash})
		bundle.BytesRead += int64(len(content))
		collectedPaths[path] = int64(len(content))
		fullyExamined[path] = completeContent
	}
	for _, path := range paths {
		result := domain.CollectionTargetResult{Target: targetByPath[path], Status: domain.TargetCollected, Bytes: collectedPaths[path]}
		if outcome, ok := outcomes[path]; ok {
			result.Status = outcome.Status
			result.Message = outcome.Message
		} else if _, ok := collectedPaths[path]; !ok {
			result.Status = domain.TargetNotFound
			result.Message = "provedor não devolveu o alvo solicitado"
			if len(result.Target.Capabilities) > 0 {
				bundle.Complete = false
			}
		}
		bundle.Targets = append(bundle.Targets, result)
	}
	for _, path := range extraPaths {
		if outcome, ok := outcomes[path]; ok {
			outcome.Target = domain.ExtractionTarget{Path: path, Kind: kinds[path]}
			outcome.Bytes = collectedPaths[path]
			bundle.Targets = append(bundle.Targets, outcome)
		}
	}
	bundle.RequirementCoverage = finalizeRequirementCoverage(requirementSelections, bundle.TreeComplete, fullyExamined)
	if bundle.ImplementationSearch != nil {
		readFiles := []domain.ExtractedFile{}
		for _, item := range bundle.Items {
			readFiles = append(readFiles, domain.ExtractedFile{Path: item.Path, Content: item.Content})
		}
		validated := ValidateImplementationRequirements(implementationQuery, *bundle.ImplementationSearch, readFiles)
		bundle.ImplementationSearch = &validated
	}
	if bundle.BytesRead >= plan.Budget.TotalBytes {
		bundle.Complete = false
	}
	return bundle, nil
}

// Compare declarations to raw bytes, before any deliberate budget truncation.
func validEvidenceFileSize(file domain.ExtractedFile, treeSize int64) bool {
	size := int64(len(file.Content))
	return file.Size >= 0 && treeSize >= 0 && (file.Size == 0 || file.Size == size) && (treeSize == 0 || treeSize == size)
}
