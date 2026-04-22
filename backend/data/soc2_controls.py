SOC2_FRAMEWORK = {
    "framework": "SOC2",
    "version": "2017 Trust Services Criteria",
    "display_name": "SOC 2 Type II",
}

SOC2_CONTROLS = [
    # CC1 — Control Environment
    {
        "control_id": "SOC2-CC1-1",
        "framework": "SOC2",
        "phase": None,
        "section": "CC1.1",
        "title": "COSO Principle 1 — Commitment to Integrity and Ethics",
        "description": "The entity demonstrates a commitment to integrity and ethical values.",
        "category": "Control Environment",
        "nlp_keywords": ["integrity", "ethics", "code of conduct", "values", "tone at the top"],
        "severity_band": "HIGH",
        "risk_weight": 0.75,
        "legal_consequence": "Weak control environment undermines all other SOC 2 controls.",
        "penalty_max_inr": None,
        "cross_maps": {"ISO27001": ["A.5.1", "A.6.1"]},
        "remediation": [
            "Establish and publish a Code of Conduct",
            "Conduct annual ethics training for all staff",
            "Implement whistleblower policy"
        ],
        "evidence_types": ["Code of Conduct", "Ethics Training Records", "Whistleblower Policy"],
        "sdf_only": False
    },
    {
        "control_id": "SOC2-CC1-2",
        "framework": "SOC2",
        "phase": None,
        "section": "CC1.2",
        "title": "Board Independence and Oversight",
        "description": "The board of directors demonstrates independence from management and exercises oversight of internal controls.",
        "category": "Control Environment",
        "nlp_keywords": ["board", "oversight", "independence", "governance", "audit committee"],
        "severity_band": "MEDIUM",
        "risk_weight": 0.65,
        "legal_consequence": "Lack of board oversight increases risk of management override.",
        "penalty_max_inr": None,
        "cross_maps": {"ISO27001": ["A.5.1"]},
        "remediation": [
            "Establish an independent audit committee",
            "Document board oversight responsibilities",
            "Conduct quarterly board security reviews"
        ],
        "evidence_types": ["Board Meeting Minutes", "Audit Committee Charter", "Governance Policy"],
        "sdf_only": False
    },
    {
        "control_id": "SOC2-CC1-3",
        "framework": "SOC2",
        "phase": None,
        "section": "CC1.3",
        "title": "Organisational Structure and Reporting Lines",
        "description": "Management establishes structures, reporting lines, and appropriate authorities to pursue objectives.",
        "category": "Control Environment",
        "nlp_keywords": ["organisational structure", "reporting lines", "authority", "responsibility", "org chart"],
        "severity_band": "MEDIUM",
        "risk_weight": 0.60,
        "legal_consequence": "Unclear responsibilities lead to control gaps.",
        "penalty_max_inr": None,
        "cross_maps": {"ISO27001": ["A.5.2"]},
        "remediation": [
            "Publish and maintain current organisational chart",
            "Define security roles and responsibilities",
            "Document escalation procedures"
        ],
        "evidence_types": ["Org Chart", "RACI Matrix", "Job Descriptions"],
        "sdf_only": False
    },

    # CC2 — Communication and Information
    {
        "control_id": "SOC2-CC2-1",
        "framework": "SOC2",
        "phase": None,
        "section": "CC2.1",
        "title": "Information Quality and Communication",
        "description": "The entity obtains or generates and uses relevant, quality information to support internal control functioning.",
        "category": "Communication and Information",
        "nlp_keywords": ["information quality", "communication", "reporting", "data accuracy", "internal communication"],
        "severity_band": "MEDIUM",
        "risk_weight": 0.65,
        "legal_consequence": "Poor information quality leads to ineffective controls.",
        "penalty_max_inr": None,
        "cross_maps": {"ISO27001": ["A.5.34"]},
        "remediation": [
            "Implement data quality validation procedures",
            "Establish internal security reporting mechanisms",
            "Define information classification policy"
        ],
        "evidence_types": ["Information Classification Policy", "Data Quality Reports", "Communication Logs"],
        "sdf_only": False
    },
    {
        "control_id": "SOC2-CC2-2",
        "framework": "SOC2",
        "phase": None,
        "section": "CC2.2",
        "title": "External Communication of Objectives",
        "description": "The entity communicates with external parties regarding matters affecting internal control functioning.",
        "category": "Communication and Information",
        "nlp_keywords": ["external communication", "disclosure", "transparency", "stakeholders", "privacy notice"],
        "severity_band": "MEDIUM",
        "risk_weight": 0.60,
        "legal_consequence": "Failure to communicate security commitments to customers.",
        "penalty_max_inr": None,
        "cross_maps": {"DPDP": ["DPDP-002"], "GDPR": ["Art.13"]},
        "remediation": [
            "Publish security and privacy commitments on website",
            "Provide customers with system description",
            "Establish customer security notification procedures"
        ],
        "evidence_types": ["Privacy Policy", "Security Commitments Page", "Customer Notifications"],
        "sdf_only": False
    },

    # CC3 — Risk Assessment
    {
        "control_id": "SOC2-CC3-1",
        "framework": "SOC2",
        "phase": None,
        "section": "CC3.1",
        "title": "Risk Identification and Assessment",
        "description": "The entity specifies objectives with sufficient clarity to enable identification and assessment of risks.",
        "category": "Risk Assessment",
        "nlp_keywords": ["risk assessment", "risk identification", "risk register", "threat", "vulnerability"],
        "severity_band": "HIGH",
        "risk_weight": 0.80,
        "legal_consequence": "Unidentified risks lead to unmitigated security incidents.",
        "penalty_max_inr": None,
        "cross_maps": {"ISO27001": ["A.5.7", "A.8.8"]},
        "remediation": [
            "Conduct annual formal risk assessment",
            "Maintain a risk register with owners and mitigations",
            "Review risk register quarterly"
        ],
        "evidence_types": ["Risk Assessment Report", "Risk Register", "Risk Treatment Plan"],
        "sdf_only": False
    },
    {
        "control_id": "SOC2-CC3-2",
        "framework": "SOC2",
        "phase": None,
        "section": "CC3.2",
        "title": "Fraud Risk Assessment",
        "description": "The entity considers the potential for fraud in assessing risks to the achievement of objectives.",
        "category": "Risk Assessment",
        "nlp_keywords": ["fraud", "fraud risk", "misappropriation", "financial fraud", "insider threat"],
        "severity_band": "HIGH",
        "risk_weight": 0.75,
        "legal_consequence": "Unaddressed fraud risk exposes the entity to financial and reputational damage.",
        "penalty_max_inr": None,
        "cross_maps": {"ISO27001": ["A.5.7"]},
        "remediation": [
            "Conduct annual fraud risk assessment",
            "Implement segregation of duties",
            "Deploy fraud detection monitoring"
        ],
        "evidence_types": ["Fraud Risk Assessment", "Segregation of Duties Matrix", "Fraud Detection Logs"],
        "sdf_only": False
    },

    # CC4 — Monitoring
    {
        "control_id": "SOC2-CC4-1",
        "framework": "SOC2",
        "phase": None,
        "section": "CC4.1",
        "title": "Ongoing and Separate Evaluations",
        "description": "The entity selects, develops, and performs ongoing and separate evaluations to ascertain whether controls are present and functioning.",
        "category": "Monitoring",
        "nlp_keywords": ["monitoring", "evaluation", "internal audit", "control testing", "continuous monitoring"],
        "severity_band": "HIGH",
        "risk_weight": 0.80,
        "legal_consequence": "Without monitoring, control failures go undetected.",
        "penalty_max_inr": None,
        "cross_maps": {"ISO27001": ["A.5.35", "A.5.36"]},
        "remediation": [
            "Implement continuous security monitoring",
            "Conduct quarterly internal control reviews",
            "Deploy SIEM for real-time alerting"
        ],
        "evidence_types": ["Monitoring Reports", "Internal Audit Reports", "SIEM Alerts"],
        "sdf_only": False
    },
    {
        "control_id": "SOC2-CC4-2",
        "framework": "SOC2",
        "phase": None,
        "section": "CC4.2",
        "title": "Remediation of Control Deficiencies",
        "description": "The entity evaluates and communicates internal control deficiencies in a timely manner.",
        "category": "Monitoring",
        "nlp_keywords": ["remediation", "deficiency", "corrective action", "control gap", "finding"],
        "severity_band": "MEDIUM",
        "risk_weight": 0.70,
        "legal_consequence": "Unresolved deficiencies accumulate into material weaknesses.",
        "penalty_max_inr": None,
        "cross_maps": {"ISO27001": ["A.5.36"]},
        "remediation": [
            "Establish deficiency tracking and remediation process",
            "Assign owners and deadlines to all findings",
            "Report remediation status to management monthly"
        ],
        "evidence_types": ["Deficiency Tracker", "Remediation Plans", "Management Reports"],
        "sdf_only": False
    },

    # CC5 — Control Activities
    {
        "control_id": "SOC2-CC5-1",
        "framework": "SOC2",
        "phase": None,
        "section": "CC5.1",
        "title": "Control Selection and Development",
        "description": "The entity selects and develops control activities that contribute to the mitigation of risks.",
        "category": "Control Activities",
        "nlp_keywords": ["control activities", "policies", "procedures", "security controls", "mitigation"],
        "severity_band": "HIGH",
        "risk_weight": 0.80,
        "legal_consequence": "Absence of control activities leaves risks unmitigated.",
        "penalty_max_inr": None,
        "cross_maps": {"ISO27001": ["A.5.1"]},
        "remediation": [
            "Document all security policies and procedures",
            "Map controls to identified risks",
            "Review and update policies annually"
        ],
        "evidence_types": ["Security Policy Library", "Control Matrix", "Policy Review Records"],
        "sdf_only": False
    },
    {
        "control_id": "SOC2-CC5-2",
        "framework": "SOC2",
        "phase": None,
        "section": "CC5.2",
        "title": "Technology General Controls",
        "description": "The entity selects and develops general control activities over technology to support achievement of objectives.",
        "category": "Control Activities",
        "nlp_keywords": ["technology controls", "IT controls", "general controls", "infrastructure", "configuration"],
        "severity_band": "HIGH",
        "risk_weight": 0.80,
        "legal_consequence": "Weak IT general controls undermine application-level controls.",
        "penalty_max_inr": None,
        "cross_maps": {"ISO27001": ["A.8.1", "A.8.9"]},
        "remediation": [
            "Implement configuration management",
            "Enforce hardening standards on all systems",
            "Conduct quarterly vulnerability scans"
        ],
        "evidence_types": ["Configuration Standards", "Vulnerability Scan Reports", "Hardening Checklists"],
        "sdf_only": False
    },
    {
        "control_id": "SOC2-CC5-3",
        "framework": "SOC2",
        "phase": None,
        "section": "CC5.3",
        "title": "Policy Deployment and Compliance",
        "description": "The entity deploys control activities through policies that establish what is expected and procedures that put policies into action.",
        "category": "Control Activities",
        "nlp_keywords": ["policy deployment", "compliance", "procedures", "enforcement", "policy acknowledgement"],
        "severity_band": "MEDIUM",
        "risk_weight": 0.70,
        "legal_consequence": "Policies without enforcement are ineffective.",
        "penalty_max_inr": None,
        "cross_maps": {"ISO27001": ["A.5.1"]},
        "remediation": [
            "Require annual policy acknowledgement from all staff",
            "Implement policy compliance monitoring",
            "Track policy exceptions with approvals"
        ],
        "evidence_types": ["Policy Acknowledgement Records", "Compliance Reports", "Exception Log"],
        "sdf_only": False
    },

    # CC6 — Logical and Physical Access Controls
    {
        "control_id": "SOC2-CC6-1",
        "framework": "SOC2",
        "phase": None,
        "section": "CC6.1",
        "title": "Logical Access Security",
        "description": "The entity implements logical access security software, infrastructure, and architectures over protected information assets.",
        "category": "Logical and Physical Access",
        "nlp_keywords": ["logical access", "access control", "authentication", "authorisation", "identity management"],
        "severity_band": "CRITICAL",
        "risk_weight": 0.95,
        "legal_consequence": "Unauthorised access to systems and data.",
        "penalty_max_inr": None,
        "cross_maps": {"ISO27001": ["A.8.2", "A.8.3"], "DPDP": ["DPDP-005"]},
        "remediation": [
            "Implement role-based access control (RBAC)",
            "Enforce multi-factor authentication (MFA) on all systems",
            "Conduct quarterly access reviews"
        ],
        "evidence_types": ["Access Control Policy", "MFA Configuration", "Access Review Reports"],
        "sdf_only": False
    },
    {
        "control_id": "SOC2-CC6-2",
        "framework": "SOC2",
        "phase": None,
        "section": "CC6.2",
        "title": "User Registration and Deregistration",
        "description": "Prior to issuing system credentials, the entity registers and authorises new internal and external users.",
        "category": "Logical and Physical Access",
        "nlp_keywords": ["user registration", "onboarding", "offboarding", "account provisioning", "deprovisioning"],
        "severity_band": "CRITICAL",
        "risk_weight": 0.90,
        "legal_consequence": "Orphaned accounts create unauthorised access risk.",
        "penalty_max_inr": None,
        "cross_maps": {"ISO27001": ["A.8.2"]},
        "remediation": [
            "Implement formal user provisioning and deprovisioning process",
            "Automate account deactivation on employee offboarding",
            "Review orphaned accounts monthly"
        ],
        "evidence_types": ["Provisioning Procedures", "Offboarding Checklist", "Orphaned Account Reports"],
        "sdf_only": False
    },
    {
        "control_id": "SOC2-CC6-3",
        "framework": "SOC2",
        "phase": None,
        "section": "CC6.3",
        "title": "Role-Based Access and Least Privilege",
        "description": "The entity authorises, modifies, or removes access to data, software, functions, and other protected information assets based on roles.",
        "category": "Logical and Physical Access",
        "nlp_keywords": ["least privilege", "role-based", "access rights", "permissions", "privilege management"],
        "severity_band": "CRITICAL",
        "risk_weight": 0.95,
        "legal_consequence": "Excessive privileges increase insider threat and breach impact.",
        "penalty_max_inr": None,
        "cross_maps": {"ISO27001": ["A.8.2", "A.8.3"]},
        "remediation": [
            "Implement least privilege principle across all systems",
            "Remove unnecessary admin privileges",
            "Conduct semi-annual access certification"
        ],
        "evidence_types": ["Access Matrix", "Privilege Review Reports", "Access Certification Records"],
        "sdf_only": False
    },
    {
        "control_id": "SOC2-CC6-4",
        "framework": "SOC2",
        "phase": None,
        "section": "CC6.4",
        "title": "Physical Access Restrictions",
        "description": "The entity restricts physical access to facilities and protected information assets to authorised personnel.",
        "category": "Logical and Physical Access",
        "nlp_keywords": ["physical access", "data centre", "facility", "badge", "visitor log"],
        "severity_band": "HIGH",
        "risk_weight": 0.80,
        "legal_consequence": "Unauthorised physical access to systems and data.",
        "penalty_max_inr": None,
        "cross_maps": {"ISO27001": ["A.7.1", "A.7.2"]},
        "remediation": [
            "Implement badge access control for all facilities",
            "Maintain visitor logs",
            "Conduct quarterly physical access reviews"
        ],
        "evidence_types": ["Physical Access Logs", "Visitor Records", "Badge Access Reports"],
        "sdf_only": False
    },
    {
        "control_id": "SOC2-CC6-5",
        "framework": "SOC2",
        "phase": None,
        "section": "CC6.5",
        "title": "Logical Access Removal on Termination",
        "description": "The entity discontinues logical and physical access to protected information assets when access is no longer required.",
        "category": "Logical and Physical Access",
        "nlp_keywords": ["termination", "access removal", "offboarding", "account disable", "revocation"],
        "severity_band": "CRITICAL",
        "risk_weight": 0.90,
        "legal_consequence": "Former employees retaining access is a critical security risk.",
        "penalty_max_inr": None,
        "cross_maps": {"ISO27001": ["A.8.2"]},
        "remediation": [
            "Disable all accounts within 24 hours of termination",
            "Revoke physical access badges on last day",
            "Audit terminated employee accounts monthly"
        ],
        "evidence_types": ["Termination Checklist", "Account Disable Logs", "HR-IT Integration Records"],
        "sdf_only": False
    },
    {
        "control_id": "SOC2-CC6-6",
        "framework": "SOC2",
        "phase": None,
        "section": "CC6.6",
        "title": "Encryption of Data in Transit and at Rest",
        "description": "The entity implements controls to prevent or detect and act upon the introduction of unauthorised or malicious software.",
        "category": "Logical and Physical Access",
        "nlp_keywords": ["encryption", "data at rest", "data in transit", "TLS", "AES", "cryptography"],
        "severity_band": "CRITICAL",
        "risk_weight": 0.95,
        "legal_consequence": "Unencrypted data exposure in transit or at rest.",
        "penalty_max_inr": None,
        "cross_maps": {"ISO27001": ["A.8.24"], "DPDP": ["DPDP-005"]},
        "remediation": [
            "Enforce TLS 1.2+ for all data in transit",
            "Encrypt all data at rest using AES-256",
            "Implement key management procedures"
        ],
        "evidence_types": ["Encryption Policy", "TLS Configuration Evidence", "Key Management Procedures"],
        "sdf_only": False
    },

    # CC7 — System Operations
    {
        "control_id": "SOC2-CC7-1",
        "framework": "SOC2",
        "phase": None,
        "section": "CC7.1",
        "title": "Vulnerability and Threat Detection",
        "description": "The entity uses detection and monitoring procedures to identify changes to configurations that result in vulnerabilities.",
        "category": "System Operations",
        "nlp_keywords": ["vulnerability", "threat detection", "scanning", "penetration testing", "CVE"],
        "severity_band": "HIGH",
        "risk_weight": 0.85,
        "legal_consequence": "Undetected vulnerabilities lead to exploitable security gaps.",
        "penalty_max_inr": None,
        "cross_maps": {"ISO27001": ["A.8.8"]},
        "remediation": [
            "Conduct quarterly vulnerability scans",
            "Perform annual penetration testing",
            "Implement automated CVE monitoring"
        ],
        "evidence_types": ["Vulnerability Scan Reports", "Penetration Test Reports", "CVE Tracking Records"],
        "sdf_only": False
    },
    {
        "control_id": "SOC2-CC7-2",
        "framework": "SOC2",
        "phase": None,
        "section": "CC7.2",
        "title": "Security Incident Response",
        "description": "The entity monitors system components and the operation of those components for anomalies that are indicative of malicious acts.",
        "category": "System Operations",
        "nlp_keywords": ["incident response", "security incident", "anomaly detection", "SIEM", "alert"],
        "severity_band": "CRITICAL",
        "risk_weight": 0.95,
        "legal_consequence": "Undetected or unresponded incidents cause prolonged damage.",
        "penalty_max_inr": None,
        "cross_maps": {"ISO27001": ["A.5.24", "A.5.26"], "DPDP": ["DPDP-012"]},
        "remediation": [
            "Implement and test Incident Response Plan",
            "Deploy SIEM with 24/7 alerting",
            "Conduct annual incident response tabletop exercise"
        ],
        "evidence_types": ["Incident Response Plan", "SIEM Configuration", "Tabletop Exercise Records"],
        "sdf_only": False
    },
    {
        "control_id": "SOC2-CC7-3",
        "framework": "SOC2",
        "phase": None,
        "section": "CC7.3",
        "title": "Backup and Recovery",
        "description": "The entity evaluates security events to determine whether they could or have resulted in a failure of the entity to meet its objectives.",
        "category": "System Operations",
        "nlp_keywords": ["backup", "recovery", "disaster recovery", "RTO", "RPO", "business continuity"],
        "severity_band": "HIGH",
        "risk_weight": 0.85,
        "legal_consequence": "Data loss and service unavailability from inadequate backup.",
        "penalty_max_inr": None,
        "cross_maps": {"ISO27001": ["A.8.13", "A.8.14"]},
        "remediation": [
            "Implement automated daily backups",
            "Test backup restoration quarterly",
            "Document and test disaster recovery plan"
        ],
        "evidence_types": ["Backup Policy", "Backup Test Records", "Disaster Recovery Plan"],
        "sdf_only": False
    },
    {
        "control_id": "SOC2-CC7-4",
        "framework": "SOC2",
        "phase": None,
        "section": "CC7.4",
        "title": "Incident Notification and Communication",
        "description": "The entity communicates security incidents to affected parties and regulators as required.",
        "category": "System Operations",
        "nlp_keywords": ["incident notification", "breach notification", "customer notification", "regulator", "disclosure"],
        "severity_band": "HIGH",
        "risk_weight": 0.85,
        "legal_consequence": "Failure to notify affected parties of security incidents.",
        "penalty_max_inr": None,
        "cross_maps": {"DPDP": ["DPDP-012"], "GDPR": ["Art.33", "Art.34"]},
        "remediation": [
            "Define incident notification thresholds and timelines",
            "Prepare customer notification templates",
            "Establish regulator notification procedures"
        ],
        "evidence_types": ["Notification Procedures", "Communication Templates", "Incident Notification Logs"],
        "sdf_only": False
    },

    # CC8 — Change Management
    {
        "control_id": "SOC2-CC8-1",
        "framework": "SOC2",
        "phase": None,
        "section": "CC8.1",
        "title": "Change Management Process",
        "description": "The entity authorises, designs, develops or acquires, configures, documents, tests, approves, and implements changes to infrastructure, data, software, and procedures.",
        "category": "Change Management",
        "nlp_keywords": ["change management", "change control", "release management", "deployment", "approval"],
        "severity_band": "HIGH",
        "risk_weight": 0.85,
        "legal_consequence": "Unauthorised changes introduce vulnerabilities and instability.",
        "penalty_max_inr": None,
        "cross_maps": {"ISO27001": ["A.8.32"]},
        "remediation": [
            "Implement formal change management process with approvals",
            "Require testing in staging before production deployment",
            "Maintain change log with rollback procedures"
        ],
        "evidence_types": ["Change Management Policy", "Change Tickets", "Deployment Approvals"],
        "sdf_only": False
    },
    {
        "control_id": "SOC2-CC8-2",
        "framework": "SOC2",
        "phase": None,
        "section": "CC8.2",
        "title": "Vendor and Third-Party Management",
        "description": "The entity assesses and manages risks associated with vendors and business partners.",
        "category": "Change Management",
        "nlp_keywords": ["vendor", "third party", "supplier", "vendor assessment", "due diligence"],
        "severity_band": "HIGH",
        "risk_weight": 0.80,
        "legal_consequence": "Third-party breaches propagate to the entity.",
        "penalty_max_inr": None,
        "cross_maps": {"ISO27001": ["A.5.19", "A.5.20"], "DPDP": ["DPDP-014"]},
        "remediation": [
            "Conduct security assessments of all critical vendors",
            "Include security requirements in vendor contracts",
            "Review vendor security posture annually"
        ],
        "evidence_types": ["Vendor Assessment Reports", "Vendor Contracts", "Third-Party Risk Register"],
        "sdf_only": False
    },

    # CC9 — Risk Mitigation
    {
        "control_id": "SOC2-CC9-1",
        "framework": "SOC2",
        "phase": None,
        "section": "CC9.1",
        "title": "Risk Mitigation Activities",
        "description": "The entity identifies, selects, and develops risk mitigation activities for risks arising from potential business disruptions.",
        "category": "Risk Mitigation",
        "nlp_keywords": ["risk mitigation", "business continuity", "resilience", "contingency", "risk treatment"],
        "severity_band": "HIGH",
        "risk_weight": 0.80,
        "legal_consequence": "Unmitigated risks materialise into incidents and outages.",
        "penalty_max_inr": None,
        "cross_maps": {"ISO27001": ["A.5.29", "A.5.30"]},
        "remediation": [
            "Develop and test Business Continuity Plan",
            "Implement risk treatment plans for all HIGH/CRITICAL risks",
            "Review and update BCP annually"
        ],
        "evidence_types": ["Business Continuity Plan", "Risk Treatment Plans", "BCP Test Records"],
        "sdf_only": False
    },
]
