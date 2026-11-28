export interface TransliterationEvidence {
  similarity_score: number
  transliterated_name: string
  matched_candidate: string
  transliteration_scheme: string
  source_script: string
  target_script: string
  candidate_generation_truncated: boolean
}

export interface PartPair {
  original_index: number
  candidate_index: number
  original_part: string
  candidate_part: string
  similarity_score: number
  status:
    | 'exact'
    | 'transliteration_match'
    | 'similar'
    | 'transliteration_similar'
    | 'initial_match'
  method: string
  matched_candidate?: string
  transliterated_name?: string
  romanized_original_part?: string
  romanized_candidate_part?: string
}

export interface ScreeningResult {
  original_name: string
  candidate_name: string
  normalized_original: string
  normalized_candidate: string
  similarity_score: number
  verdict: string
  method: string
  reasons: string[]
  detected_scripts: {
    original: string
    candidate: string
  }
  transliteration_evidence: TransliterationEvidence | null
}

export interface ExplanationResult {
  common_parts: string[]
  missing_parts: string[]
  additional_parts: string[]
  spelling_differences: {
    original_part: string
    candidate_part: string
    similarity_score: number
  }[]
  transliteration_matches: {
    original_part: string
    candidate_part: string
    transliterated_name: string
    matched_candidate: string
    similarity_score: number
  }[]
  part_alignment: PartPair[]
  name_order_changed: boolean
  recommendation: 'manual_review'
  explanation: string
  review_guidance: string
}

export interface AnalysisResponse {
  screening: ScreeningResult
  explanation: ExplanationResult
}

export interface LinguistParse {
  input_name: string
  normalized_name: string
  detected_script: string
  raw_script: string
  homoglyph_detected: boolean
  parts: string[]
  romanized_full: string
  is_single_name: boolean
  naming_convention: string
  likely_given_names: string[]
  likely_family_names: string[]
  middle_or_patronymic_parts: string[]
  initials: { index: number; initial: string; possible_expansions: string[] }[]
  explanations: string[]
  cultural_caveat: string
}

export interface InvestigateResponse {
  verdict: string
  human_approval_required: boolean
  recommended_action: string
  confidence: number
  confidence_basis: string
  embedding_cosine: number
  review_status: string
  screening: {
    original_name: string
    candidate_name: string
    normalized_original: string
    normalized_candidate: string
    similarity_score: number
    verdict: string
    cross_script: boolean
    homoglyph_detected: boolean
    detected_scripts: {
      original: string
      candidate: string
      raw_original: string
      raw_candidate: string
    }
    transliteration_evidence: {
      source_script: string
      target_script: string
      romanized_original: string
      romanized_candidate: string
      schemes: string[]
      similarity_score: number
    } | null
    alignment: {
      score: number
      pairs: PartPair[]
      unmatched_original: string[]
      unmatched_candidate: string[]
      order_changed: boolean
      fully_aligned: boolean
    }
    reasons: string[]
  }
  linguist: {
    original: LinguistParse
    candidate: LinguistParse
    initial_expansions_matched: { side: string; initial: string; candidate_expansion: string }[]
    cross_script_pair: boolean
    any_homoglyph_detected: boolean
  }
  metadata_checks: {
    dob: { status: string; detail: string }
    location: { status: string; detail: string }
    aliases: { status: string; detail: string; score?: number }
  }
  supporting_evidence: string[]
  conflicting_evidence: string[]
  missing_information: string[]
  counterfactual_checks: string[]
  explanation: string
  review_guidance: string
}

export interface WatchlistCandidate {
  rank: number
  record_id: string
  list_source: string
  program: string
  primary_name: string
  script: string
  aliases: string[]
  dob: string | null
  country: string | null
  matched_surface: string
  matched_on: string
  retrieval_score: number
  similarity_score: number
  verdict: string
  confidence: number
  human_approval_required: boolean
  review_status: string
  adjudication: InvestigateResponse
}

export interface WatchlistResponse {
  query_name: string
  query_dob: string | null
  query_location: string | null
  watchlist_metadata: {
    source_type: string
    notice: string
    scripts_covered: string[]
  }
  index_backend: string
  model_status: string
  retrieval_latency_ms: number
  total_watchlist_records: number
  candidates: WatchlistCandidate[]
}

export interface BulkRowResult {
  row: number
  case_key: string
  original_name: string
  candidate_name: string
  original_script: string
  candidate_script: string
  similarity_score: number
  verdict: string
  adjudicator_verdict: string
  human_review_status: string
  explanation: string
  matched_source: string
}

export interface BulkScreenResponse {
  mode: string
  total_valid_rows: number
  validation_errors: { row: number; error: string }[]
  results: BulkRowResult[]
}

export interface SingleAdversaryResponse {
  input_name: string
  total_attacks: number
  before_asr: number
  after_asr: number
  governance_notice: string
  attacks: {
    category: string
    original: string
    attacked: string
    before_score: number
    before_evaded: boolean
    after_score: number
    after_verdict: string
    after_evaded: boolean
    homoglyph_detected: boolean
    human_validation_status: string
  }[]
}

export interface EvaluationMetrics {
  total: number
  true_positive: number
  true_negative: number
  false_positive: number
  false_negative: number
  manual_review: number
  error_count: number
  automatic_coverage: number
  manual_review_rate: number
  precision: number
  recall: number
  f1_score: number
}

export interface EvaluationReport {
  label_type: string
  label_notice: string
  overall: EvaluationMetrics
  by_category: Record<string, EvaluationMetrics>
  verdict_counts: Record<string, number>
}

export interface EvaluationResponse {
  benchmark: EvaluationReport
  supplementary: EvaluationReport
}

export interface BaselineStats {
  total: number
  covered: number
  coverage: number
  true_positive: number
  true_negative: number
  false_positive: number
  false_negative: number
  precision: number
  recall: number
  f1: number
  fpr: number
  fnr: number
}

export interface ComprehensiveEvaluationResponse {
  generated_at_utc: string
  governance_notice: string
  dataset_statistics: {
    dataset_name: string
    total_pairs: number
    unique_entities: number
    entities_per_split: Record<string, number>
    leakage_check: Record<string, number>
    splits: Record<string, number>
    categories: Record<string, number>
    script_pairs: Record<string, number>
    origin_groups_audit_only: Record<string, number>
  }
  baselines_test: {
    split: string
    total_pairs: number
    label_notice: string
    embedding_model_status: string
    methods: Record<
      string,
      {
        overall: BaselineStats
        by_script_pair: Record<string, BaselineStats>
      }
    >
  }
  retriever_untrained_test: {
    recall_at_1: number
    recall_at_5: number
    recall_at_10: number
    mrr: number
    mean_latency_ms: number
    p95_latency_ms: number
    index_backend: string
    model_status: string
    by_query_script: Record<
      string,
      { total: number; recall_at_1: number; recall_at_5: number; recall_at_10: number }
    >
  }
  retriever_trained_test: {
    recall_at_1: number
    recall_at_5: number
    recall_at_10: number
    mrr: number
    mean_latency_ms: number
    p95_latency_ms: number
    index_backend: string
    model_status: string
    by_query_script: Record<
      string,
      { total: number; recall_at_1: number; recall_at_5: number; recall_at_10: number }
    >
  }
  adversary_red_team: {
    total_attacks: number
    overall_before_asr: number
    overall_after_asr: number
    governance_notice: string
    by_category: Record<
      string,
      {
        total: number
        before_asr: number
        after_asr: number
        before_evaded: number
        after_evaded: number
        successful_examples: { original: string; attacked: string; after_score: number; after_verdict: string }[]
        unsuccessful_examples: { original: string; attacked: string; after_score: number; after_verdict: string }[]
      }
    >
    retraining_cycle: {
      executed: boolean
      train_attack_pairs_human_validated: number
      test_attack_queries: number
      retriever_top10_asr_before: number
      retriever_top10_asr_after: number
      retriever_top10_recall_before: number
      retriever_top10_recall_after: number
    }
  }
  risk_control: {
    certification_status: string
    risk_definition: string
    method: string
    confidence_level: number
    target_risk_alpha: number
    selected_threshold: number
    calibration_sample_size: number
    test_positive_sample_size: number
    test_negative_sample_size: number
    observed_miss_rate_test: number
    clopper_pearson_ucb_test: number
    hoeffding_ucb_test: number
    observed_false_alert_rate_test: number
    manual_review_volume_test: number
    threshold_sweep: {
      threshold: number
      cal_fnr: number
      cal_cp_ucb: number
      test_fnr: number
      test_cp_ucb: number
      test_fpr: number
      manual_review_volume: number
      manual_review_rate: number
    }[]
    assumptions: string[]
    limitations: string[]
  }
  fairness_audit: {
    split: string
    total_pairs: number
    origin_metadata_used_in_matching: boolean
    ethnicity_or_religion_inferred: boolean
    mitigation_description: string
    fpr_gap_change: number
    fnr_gap_change: number
    before_mitigation: {
      fpr_gap: number
      fnr_gap: number
      groups: Record<string, FairnessGroupMetric>
    }
    after_mitigation: {
      fpr_gap: number
      fnr_gap: number
      groups: Record<string, FairnessGroupMetric>
    }
    limitations: string[]
  }
  explanation_quality: {
    samples_audited: number
    schema_completeness_rate: number
    manual_review_compliance_rate: number
    score_consistency_rate: number
    human_adjudicator_agreement: string
  }
  performance: {
    samples_measured: number
    mean_latency_ms: number
    p50_latency_ms: number
    p95_latency_ms: number
    cost_per_1000_checks_usd: number
    cost_note: string
  }
}

export interface FairnessGroupMetric {
  sample_size: number
  positive_count: number
  negative_count: number
  false_positives: number
  false_negatives: number
  manual_review_count: number
  fpr: number
  fpr_wilson_95_ci: [number, number]
  fnr: number
  fnr_wilson_95_ci: [number, number]
  manual_review_rate: number
  insufficient_data_warning: boolean
  warnings: string[]
}
