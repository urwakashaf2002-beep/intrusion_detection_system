export const STUDENT = {
  name: 'Urwa Kashaf',
  roll: '231984',
  section: 'BSSE - 7B',
  repo: 'https://github.com/urwakashaf2002-beep/intrusion_detection_system',
  pages: 'https://urwakashaf2002-beep.github.io/intrusion_detection_system/',
};

export const BASE_PAPER = {
  title: 'End-to-End Threat Hunting with a Novel Multiclass Dataset for Intelligent Intrusion Detection',
  authors: 'Q. Abu Al-Haija, Z. Masoud, A. Yasin, K. Alesawi, Y. Alkarnawi',
  venue: 'TechRxiv preprint, 7 August 2025',
  doi: '10.36227/techrxiv.175459955.56010835/v1',
  models: ['Naive Bayes', 'Logistic Regression', 'Random Forest', 'Decision Tree', 'FNN', 'MLP', 'Shallow CNN', 'Deep CNN'],
  gap: [
    'Every detection is reported as just "attack X" — no severity or priority.',
    'A port scan and a remote-code-execution look equally urgent to the analyst.',
    'No explanation of WHY a packet was flagged.',
    'Only a Streamlit demo; no input contract, no validation, no API (listed as future work: "Enhanced GUI", "SIEM integration").',
  ],
};

export interface Ref {
  id: number;
  cite: string;
  title: string;
  venue: string;
  link: string;
  use: string;
  tag: 'Base' | 'Severity' | 'Triage' | 'XAI' | 'Models' | 'Method';
}

export const LITERATURE: Ref[] = [
  { id: 1, tag: 'Base', cite: 'Abu Al-Haija et al., 2025',
    title: 'End-to-End Threat Hunting with a Novel Multiclass Dataset for Intelligent Intrusion Detection',
    venue: 'TechRxiv preprint, 2025', link: 'https://doi.org/10.36227/techrxiv.175459955.56010835/v1',
    use: 'Base paper and LSNM2024 dataset. Detection and attack-type classification only; no severity, no explanation.' },
  { id: 2, tag: 'Severity', cite: 'FIRST, 2019',
    title: 'Common Vulnerability Scoring System v3.1: Specification Document',
    venue: 'Forum of Incident Response and Security Teams', link: 'https://www.first.org/cvss/v3.1/specification-document',
    use: 'Official base-score equations implemented in backend/severity.py to score every attack type (0 – 10).' },
  { id: 3, tag: 'Severity', cite: 'Strom et al., 2018',
    title: 'MITRE ATT&CK: Design and Philosophy',
    venue: 'MITRE Technical Report MP180360', link: 'https://attack.mitre.org/docs/ATTACK_Design_and_Philosophy_March_2020.pdf',
    use: 'Each LSNM2024 attack type is mapped to an ATT&CK technique ID (e.g. T1190, T1110.001, T1557.002).' },
  { id: 4, tag: 'Method', cite: 'NIST SP 800-30 Rev.1, 2012',
    title: 'Guide for Conducting Risk Assessments',
    venue: 'National Institute of Standards and Technology', link: 'https://doi.org/10.6028/NIST.SP.800-30r1',
    use: 'Risk = likelihood × impact. Our risk score = P(attack) × expected CVSS.' },
  { id: 5, tag: 'Method', cite: 'NIST SP 800-61 Rev.3, 2025',
    title: 'Incident Response Recommendations and Considerations for Cybersecurity Risk Management: A CSF 2.0 Community Profile',
    venue: 'National Institute of Standards and Technology, April 2025', link: 'https://doi.org/10.6028/NIST.SP.800-61r3',
    use: 'Basis of the per-attack response playbook (contain, eradicate, recover).' },
  { id: 6, tag: 'Triage', cite: 'Alahmadi, Axon & Martinovic, 2022',
    title: '99% False Positives: A Qualitative Study of SOC Analysts’ Perspectives on Security Alarms',
    venue: 'USENIX Security Symposium 2022', link: 'https://www.usenix.org/conference/usenixsecurity22/presentation/alahmadi',
    use: 'Evidence of alert fatigue: analysts need prioritised, explained alerts, not more raw alerts.' },
  { id: 7, tag: 'Triage', cite: 'Hassan et al., 2019',
    title: 'NoDoze: Combatting Threat Alert Fatigue with Automated Provenance Triage',
    venue: 'NDSS Symposium 2019', link: 'https://www.ndss-symposium.org/ndss-paper/nodoze-combatting-threat-alert-fatigue-with-automated-provenance-triage/',
    use: 'Shows the value of automatically ranking alerts by anomaly/threat score.' },
  { id: 8, tag: 'XAI', cite: 'Kalakoti, Vaarandi, Bahşi & Nõmm, 2025',
    title: 'Evaluating Explainable AI for Deep Learning-Based Network Intrusion Detection System Alert Classification',
    venue: 'ICISSP 2025 (SciTePress), pp. 47–58', link: 'https://arxiv.org/abs/2506.07882',
    use: 'Recent work: SHAP-style explanations match what SOC analysts consider important for alert prioritisation.' },
  { id: 9, tag: 'XAI', cite: 'Lundberg & Lee, 2017',
    title: 'A Unified Approach to Interpreting Model Predictions',
    venue: 'NeurIPS 2017', link: 'https://proceedings.neurips.cc/paper/2017/hash/8a20a8621978632d76c43dfd28b67767-Abstract.html',
    use: 'SHAP values: per-feature contribution of each prediction.' },
  { id: 10, tag: 'XAI', cite: 'Lundberg et al., 2020',
    title: 'From Local Explanations to Global Understanding with Explainable AI for Trees',
    venue: 'Nature Machine Intelligence 2, 56–67', link: 'https://doi.org/10.1038/s42256-019-0138-9',
    use: 'TreeSHAP — exact, fast SHAP for tree ensembles; used natively by LightGBM (pred_contrib).' },
  { id: 11, tag: 'XAI', cite: 'Wang, Zheng, Yang & Wang, 2020',
    title: 'An Explainable Machine Learning Framework for Intrusion Detection Systems',
    venue: 'IEEE Access 8, 73127–73141', link: 'https://doi.org/10.1109/ACCESS.2020.2988359',
    use: 'Applies SHAP to IDS to explain local and global decisions.' },
  { id: 12, tag: 'Models', cite: 'Ke et al., 2017',
    title: 'LightGBM: A Highly Efficient Gradient Boosting Decision Tree',
    venue: 'NeurIPS 2017', link: 'https://proceedings.neurips.cc/paper/2017/hash/6449f44a102fde848669bdd9eb6b76fa-Abstract.html',
    use: 'New model (not in base paper) — deployed detector.' },
  { id: 13, tag: 'Models', cite: 'Chen & Guestrin, 2016',
    title: 'XGBoost: A Scalable Tree Boosting System',
    venue: 'ACM KDD 2016, pp. 785–794', link: 'https://doi.org/10.1145/2939672.2939785',
    use: 'New model (not in base paper).' },
  { id: 14, tag: 'Models', cite: 'Geurts, Ernst & Wehenkel, 2006',
    title: 'Extremely Randomized Trees',
    venue: 'Machine Learning 63(1), 3–42', link: 'https://doi.org/10.1007/s10994-006-6226-1',
    use: 'New model (not in base paper).' },
  { id: 15, tag: 'Method', cite: 'Arp et al., 2022',
    title: 'Dos and Don’ts of Machine Learning in Computer Security',
    venue: 'USENIX Security Symposium 2022', link: 'https://www.usenix.org/conference/usenixsecurity22/presentation/arp',
    use: 'Pitfalls we guard against: data leakage (targets removed from inputs), inappropriate baselines, lab-only settings.' },
  { id: 16, tag: 'Method', cite: 'Sommer & Paxson, 2010',
    title: 'Outside the Closed World: On Using Machine Learning for Network Intrusion Detection',
    venue: 'IEEE Symposium on Security and Privacy 2010', link: 'https://doi.org/10.1109/SP.2010.25',
    use: 'Motivation for fixed input ranges + out-of-distribution warnings: ML IDS fails silently on unseen traffic.' },
];
