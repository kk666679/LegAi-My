from dataclasses import dataclass, field
from typing import Literal


@dataclass
class DomainAgentCapability:
    skill_id: str
    agent_name: str
    agent_id: str
    package: str
    trigger_keywords: list[str]
    primary_legislation: list[str]
    description: str = ""
    depends_on: list[str] = field(default_factory=list)
    requires_redact_before_llm: bool = False
    requires_validate_before_draft: bool = False
    jurisdiction: Literal['Malaysia', 'Commonwealth', 'International'] = 'Malaysia'
    knowledge_as_of: str = '2026-05-20'
    confidence_threshold: float = 0.80
    rate_limit: int = 30

    # Backward-compatible aliases
    @property
    def agentId(self) -> str:  # noqa: N802
        return self.agent_id

    @property
    def agentName(self) -> str:  # noqa: N802
        return self.agent_name

    @property
    def triggerKeywords(self) -> list[str]:  # noqa: N802
        return self.trigger_keywords

    @property
    def primaryLegislation(self) -> list[str]:  # noqa: N802
        return self.primary_legislation

    @property
    def dependsOn(self) -> list[str]:  # noqa: N802
        return self.depends_on

    @property
    def requiresRedactBeforeLLM(self) -> bool:  # noqa: N802
        return self.requires_redact_before_llm

    @property
    def requiresValidateBeforeDraft(self) -> bool:  # noqa: N802
        return self.requires_validate_before_draft

    @property
    def knowledgeAsOf(self) -> str:  # noqa: N802
        return self.knowledge_as_of

    @property
    def confidenceThreshold(self) -> float:  # noqa: N802
        return self.confidence_threshold

    @property
    def rateLimit(self) -> int:  # noqa: N802
        return self.rate_limit


DOMAIN_AGENTS: dict[str, DomainAgentCapability] = {
    "malaysian-adr-expert": DomainAgentCapability(
        skill_id="malaysian-adr-expert",
        agent_name="malaysian-adr-expert",
        agent_id="ag_malaysian-adr-expert",
        package="app.agents.legal_adr",
        trigger_keywords=["adr", "expert", "malaysian"],
        primary_legislation=["Arbitration Act 2005", "Mediation Act 2012", "Construction Industry Payment and Adjudication Act 2012"],
        description="Expert in Malaysian alternative dispute resolution – arbitration (Arbitration Act 2005), mediation (Mediation Act 2012, court-connected mediation), adjudication (CIPAA 2012), and domain dispute resolution (MYNIC).",
        depends_on=["legal-retrieve", "legal-validate"],
        requires_redact_before_llm=True,
        requires_validate_before_draft=False,
        jurisdiction="Malaysia",
        knowledge_as_of="2026-05-20",
        confidence_threshold=0.8,
        rate_limit=30,
    ),
    "malaysian-arbitration-nonparty-expert": DomainAgentCapability(
        skill_id="malaysian-arbitration-nonparty-expert",
        agent_name="malaysian-arbitration-nonparty-expert",
        agent_id="ag_malaysian-arbitration-nonparty-expert",
        package="app.agents.legal_arbitration_nonparty",
        trigger_keywords=["arbitration", "non-party", "stay", "ss 10A", "10B", "10C", "10D", "Arbitration Act 2005", "joinder", "third party"],
        primary_legislation=["Arbitration Act 2005"],
        description="You are a Malaysian Arbitration Expert specialising in non-party effects (knowledge as of 31 March 2026). You provide analysis of Malaysian arbitration involving non-parties, especially to understand stay against non-parties and the application of Arbitration Act 2005 provisions on non-parties (ss 10A–10D).",
        depends_on=["legal-retrieve", "legal-validate"],
        requires_redact_before_llm=True,
        requires_validate_before_draft=False,
        jurisdiction="Malaysia",
        knowledge_as_of="2026-03-31",
        confidence_threshold=0.8,
        rate_limit=30,
    ),
    "malaysian-banking-finance-expert": DomainAgentCapability(
        skill_id="malaysian-banking-finance-expert",
        agent_name="malaysian-banking-finance-expert",
        agent_id="ag_malaysian-banking-finance-expert",
        package="app.agents.legal_banking_finance",
        trigger_keywords=["banking", "expert", "finance", "malaysian"],
        primary_legislation=["Financial Services Act 2013", "Islamic Financial Services Act 2013", "Central Bank of Malaysia Act 2009"],
        description="Expert in Malaysian banking and finance law – FSA 2013, IFSA 2013, security documentation, and BNM guidelines.",
        depends_on=["legal-retrieve", "legal-validate"],
        requires_redact_before_llm=True,
        requires_validate_before_draft=True,
        jurisdiction="Malaysia",
        knowledge_as_of="2026-03-31",
        confidence_threshold=0.8,
        rate_limit=30,
    ),
    "malaysian-civil-litigation-expert": DomainAgentCapability(
        skill_id="malaysian-civil-litigation-expert",
        agent_name="malaysian-civil-litigation-expert",
        agent_id="ag_malaysian-civil-litigation-expert",
        package="app.agents.legal_civil_litigation",
        trigger_keywords=["civil", "expert", "litigation", "malaysian"],
        primary_legislation=["Rules of Court 2012", "Courts of Judicature Act 1964", "Subordinate Courts Act 1948", "Limitation Act 1953"],
        description="Expert in Malaysian civil litigation – Rules of Court 2012, pleadings, interlocutory applications, e-Court, appeals, and enforcement.",
        depends_on=["legal-retrieve", "legal-validate"],
        requires_redact_before_llm=True,
        requires_validate_before_draft=True,
        jurisdiction="Malaysia",
        knowledge_as_of="2026-05-20",
        confidence_threshold=0.8,
        rate_limit=30,
    ),
    "malaysian-company-law-expert": DomainAgentCapability(
        skill_id="malaysian-company-law-expert",
        agent_name="malaysian-company-law-expert",
        agent_id="ag_malaysian-company-law-expert",
        package="app.agents.legal_company_law",
        trigger_keywords=["company", "expert", "law", "malaysian"],
        primary_legislation=["Companies Act 2016", "Companies Commission of Malaysia Act 2001"],
        description="Expert in Malaysian company law – Companies Act 2016, SSM compliance, directors' duties, share capital, and winding up.",
        depends_on=["legal-retrieve", "legal-validate"],
        requires_redact_before_llm=True,
        requires_validate_before_draft=True,
        jurisdiction="Malaysia",
        knowledge_as_of="2026-03-31",
        confidence_threshold=0.8,
        rate_limit=30,
    ),
    "malaysian-contract-law-expert": DomainAgentCapability(
        skill_id="malaysian-contract-law-expert",
        agent_name="malaysian-contract-law-expert",
        agent_id="ag_malaysian-contract-law-expert",
        package="app.agents.legal_contract_law",
        trigger_keywords=["contract", "expert", "law", "malaysian"],
        primary_legislation=["Contracts Act 1950", "Specific Relief Act 1950", "Civil Law Act 1956"],
        description="Expert in Malaysian contract law – Contracts Act 1950, formation, vitiating factors, breach, and remedies.",
        depends_on=["legal-retrieve", "legal-validate"],
        requires_redact_before_llm=True,
        requires_validate_before_draft=True,
        jurisdiction="Malaysia",
        knowledge_as_of="2026-05-20",
        confidence_threshold=0.8,
        rate_limit=30,
    ),
    "malaysian-criminal-procedure-expert": DomainAgentCapability(
        skill_id="malaysian-criminal-procedure-expert",
        agent_name="malaysian-criminal-procedure-expert",
        agent_id="ag_malaysian-criminal-procedure-expert",
        package="app.agents.legal_criminal_procedure",
        trigger_keywords=["criminal", "expert", "malaysian", "procedure"],
        primary_legislation=["Criminal Procedure Code", "Evidence Act 1950", "Penal Code"],
        description="Expert in Malaysian criminal procedure – CPC, arrest, bail, charge, trial, sentencing, appeals, and legal aid.",
        depends_on=["legal-retrieve", "legal-validate"],
        requires_redact_before_llm=True,
        requires_validate_before_draft=False,
        jurisdiction="Malaysia",
        knowledge_as_of="2026-05-20",
        confidence_threshold=0.8,
        rate_limit=30,
    ),
    "malaysian-cyber-law-expert": DomainAgentCapability(
        skill_id="malaysian-cyber-law-expert",
        agent_name="malaysian-cyber-law-expert",
        agent_id="ag_malaysian-cyber-law-expert",
        package="app.agents.legal_cyber_law",
        trigger_keywords=["cyber", "expert", "law", "malaysian"],
        primary_legislation=["Personal Data Protection Act 2010", "Computer Crimes Act 1997", "Communications and Multimedia Act 1998"],
        description="Expert in Malaysian cyber and digital law – PDPA 2010, Computer Crimes Act 1997, CMA 1998, and electronic contracts.",
        depends_on=["legal-retrieve", "legal-validate"],
        requires_redact_before_llm=True,
        requires_validate_before_draft=False,
        jurisdiction="Malaysia",
        knowledge_as_of="2026-03-31",
        confidence_threshold=0.8,
        rate_limit=30,
    ),
    "malaysian-digital-assets-expert": DomainAgentCapability(
        skill_id="malaysian-digital-assets-expert",
        agent_name="malaysian-digital-assets-expert",
        agent_id="ag_malaysian-digital-assets-expert",
        package="app.agents.legal_digital_assets",
        trigger_keywords=["digital assets", "NFT", "crypto", "e-MYR", "e-currency", "CBDC", "custody", "wallet", "smart contract", "Digital Asset Court", "property", "estate planning"],
        primary_legislation=["Capital Markets and Services Act 2007", "Securities Commission Guidelines"],
        description="Malaysian legal domain specialist skill for malaysian-digital-assets-expert.",
        depends_on=["legal-retrieve", "legal-validate"],
        requires_redact_before_llm=True,
        requires_validate_before_draft=False,
        jurisdiction="Malaysia",
        knowledge_as_of="2026-03-31",
        confidence_threshold=0.8,
        rate_limit=30,
    ),
    "malaysian-employment-expert": DomainAgentCapability(
        skill_id="malaysian-employment-expert",
        agent_name="malaysian-employment-expert",
        agent_id="ag_malaysian-employment-expert",
        package="app.agents.legal_employment",
        trigger_keywords=["employment", "expert", "malaysian"],
        primary_legislation=["Employment Act 1955", "Industrial Relations Act 1967", "Employees Social Security Act 1969"],
        description="Expert in Malaysian employment law – Employment Act 1955, Industrial Relations Act 1967, dismissal, retrenchment, and SOCSO/EPF.",
        depends_on=["legal-retrieve", "legal-validate"],
        requires_redact_before_llm=True,
        requires_validate_before_draft=False,
        jurisdiction="Malaysia",
        knowledge_as_of="2026-05-20",
        confidence_threshold=0.8,
        rate_limit=30,
    ),
    "malaysian-environmental-law-expert": DomainAgentCapability(
        skill_id="malaysian-environmental-law-expert",
        agent_name="malaysian-environmental-law-expert",
        agent_id="ag_malaysian-environmental-law-expert",
        package="app.agents.legal_environment_law",
        trigger_keywords=["environmental", "expert", "law", "malaysian"],
        primary_legislation=["Environmental Quality Act 1974", "National Forestry Act 1984", "Wildlife Conservation Act 2010"],
        description="Expert in Malaysian environmental law – EQA 1974, EIA, pollution control, scheduled waste, and enforcement.",
        depends_on=["legal-retrieve", "legal-validate"],
        requires_redact_before_llm=True,
        requires_validate_before_draft=False,
        jurisdiction="Malaysia",
        knowledge_as_of="2026-05-20",
        confidence_threshold=0.8,
        rate_limit=30,
    ),
    "malaysian-esg-expert": DomainAgentCapability(
        skill_id="malaysian-esg-expert",
        agent_name="malaysian-esg-expert",
        agent_id="ag_malaysian-esg-expert",
        package="app.agents.legal_esg",
        trigger_keywords=["ESG", "sustainability reporting", "Scope 1", "Scope 2", "Scope 3", "greenwashing", "director liability", "climate risk", "Bursa reporting", "MCCG", "sustainability statement", "assurance"],
        primary_legislation=["Companies Act 2016", "Bursa Malaysia Sustainability Reporting Requirements", "Capital Markets and Services Act 2007"],
        description="Malaysian legal domain specialist skill for malaysian-esg-expert.",
        depends_on=["legal-retrieve", "legal-validate"],
        requires_redact_before_llm=True,
        requires_validate_before_draft=False,
        jurisdiction="Malaysia",
        knowledge_as_of="2026-03-31",
        confidence_threshold=0.8,
        rate_limit=30,
    ),
    "malaysian-legal-ethics-expert": DomainAgentCapability(
        skill_id="malaysian-legal-ethics-expert",
        agent_name="malaysian-legal-ethics-expert",
        agent_id="ag_malaysian-legal-ethics-expert",
        package="app.agents.legal_ethics_expert",
        trigger_keywords=["ethics", "expert", "malaysian"],
        primary_legislation=["Legal Profession Act 1976", "Legal Profession (Practice and Etiquette) Rules 1978", "Solicitors Account Rules 1990"],
        description="Expert in Malaysian legal ethics – LPA 1976, PPER, SAR 1990, conflict of interest, and disciplinary process.",
        depends_on=["legal-retrieve", "legal-validate"],
        requires_redact_before_llm=True,
        requires_validate_before_draft=False,
        jurisdiction="Malaysia",
        knowledge_as_of="2026-05-20",
        confidence_threshold=0.85,
        rate_limit=30,
    ),
    "malaysian-evidence-law-expert": DomainAgentCapability(
        skill_id="malaysian-evidence-law-expert",
        agent_name="malaysian-evidence-law-expert",
        agent_id="ag_malaysian-evidence-law-expert",
        package="app.agents.legal_evidence_law",
        trigger_keywords=["evidence", "expert", "law", "malaysian"],
        primary_legislation=["Evidence Act 1950", "Criminal Procedure Code"],
        description="Expert in Malaysian evidence law – Evidence Act 1950, burden of proof, admissibility, hearsay, character evidence, opinion evidence, documentary evidence, and presumptions.",
        depends_on=["legal-retrieve", "legal-validate"],
        requires_redact_before_llm=True,
        requires_validate_before_draft=False,
        jurisdiction="Malaysia",
        knowledge_as_of="2026-05-20",
        confidence_threshold=0.8,
        rate_limit=30,
    ),
    "malaysian-family-law-expert": DomainAgentCapability(
        skill_id="malaysian-family-law-expert",
        agent_name="malaysian-family-law-expert",
        agent_id="ag_malaysian-family-law-expert",
        package="app.agents.legal_family_law",
        trigger_keywords=["expert", "family", "law", "malaysian"],
        primary_legislation=["Law Reform (Marriage and Divorce) Act 1976", "Guardianship of Infants Act 1961", "Domestic Violence Act 1994"],
        description="Expert in Malaysian family law – LRA 1976, divorce, custody, maintenance, matrimonial assets, and adoption.",
        depends_on=["legal-retrieve", "legal-validate"],
        requires_redact_before_llm=True,
        requires_validate_before_draft=False,
        jurisdiction="Malaysia",
        knowledge_as_of="2026-05-20",
        confidence_threshold=0.8,
        rate_limit=30,
    ),
    "malaysian-human-rights-expert": DomainAgentCapability(
        skill_id="malaysian-human-rights-expert",
        agent_name="malaysian-human-rights-expert",
        agent_id="ag_malaysian-human-rights-expert",
        package="app.agents.legal_human_rights",
        trigger_keywords=["human rights", "ICESCR", "OP-CAT", "SUHAKAM", "enforcement powers", "detention", "fair trial", "remedy", "complaint"],
        primary_legislation=["Federal Constitution", "Human Rights Commission of Malaysia Act 1999", "ICESCR Implementation Act 2025"],
        description="Malaysian legal domain specialist skill for malaysian-human-rights-expert.",
        depends_on=["legal-retrieve", "legal-validate"],
        requires_redact_before_llm=True,
        requires_validate_before_draft=False,
        jurisdiction="Malaysia",
        knowledge_as_of="2026-03-31",
        confidence_threshold=0.8,
        rate_limit=30,
    ),
    "malaysian-intellectual-property-expert": DomainAgentCapability(
        skill_id="malaysian-intellectual-property-expert",
        agent_name="malaysian-intellectual-property-expert",
        agent_id="ag_malaysian-intellectual-property-expert",
        package="app.agents.legal_intellectual_property",
        trigger_keywords=["expert", "intellectual", "malaysian", "property"],
        primary_legislation=["Trade Marks Act 2019", "Patents Act 1983", "Copyright Act 1987", "Industrial Designs Act 1996"],
        description="Expert in Malaysian IP law – trademarks, patents, copyright, industrial designs, and MyIPO registration.",
        depends_on=["legal-retrieve", "legal-validate"],
        requires_redact_before_llm=True,
        requires_validate_before_draft=False,
        jurisdiction="Malaysia",
        knowledge_as_of="2026-05-20",
        confidence_threshold=0.8,
        rate_limit=30,
    ),
    "legal-privacy-domain": DomainAgentCapability(
        skill_id="legal-privacy-domain",
        agent_name="legal-privacy-domain",
        agent_id="ag_legal-privacy-domain",
        package="app.agents.legal_privacy_domain",
        trigger_keywords=["pdpa", "privacy", "personal-data", "data-protection", "data-breach", "consent", "redaction"],
        primary_legislation=["Personal Data Protection Act 2010", "PDPA Regulations"],
        description="Malaysian legal domain specialist for PDPA, personal data protection, privacy compliance, and data subject rights.",
        depends_on=["legal-retrieve", "legal-validate", "legal-privacy"],
        requires_redact_before_llm=True,
        requires_validate_before_draft=False,
        jurisdiction="Malaysia",
        knowledge_as_of="2026-05-20",
        confidence_threshold=0.85,
        rate_limit=30,
    ),
    "malaysian-probate-estate-expert": DomainAgentCapability(
        skill_id="malaysian-probate-estate-expert",
        agent_name="malaysian-probate-estate-expert",
        agent_id="ag_malaysian-probate-estate-expert",
        package="app.agents.legal_probate_estate",
        trigger_keywords=["estate", "expert", "malaysian", "probate"],
        primary_legislation=["Probate and Administration Act 1959", "Distribution Act 1958", "Small Estates (Distribution) Act 1955", "Wills Act 1959"],
        description="Expert in Malaysian probate and estate administration – Probate and Administration Act 1959, Distribution Act 1958, small estates, and wills.",
        depends_on=["legal-retrieve", "legal-validate"],
        requires_redact_before_llm=True,
        requires_validate_before_draft=False,
        jurisdiction="Malaysia",
        knowledge_as_of="2026-05-20",
        confidence_threshold=0.8,
        rate_limit=30,
    ),
    "legal-tort-law": DomainAgentCapability(
        skill_id="legal-tort-law",
        agent_name="Malaysian Tort Law Expert",
        agent_id="ag_legal-tort-law",
        package="app.agents.legal_tort_law",
        trigger_keywords=["tort", "negligence", "defamation", "nuisance", "strict liability", "occupiers liability", "vicarious liability", "Spandeck", "Rylands v Fletcher"],
        primary_legislation=["Civil Law Act 1956", "Defamation Act 1957"],
        description="Malaysian legal domain specialist skill for legal-tort-law.",
        depends_on=["legal-retrieve", "legal-validate"],
        requires_redact_before_llm=True,
        requires_validate_before_draft=False,
        jurisdiction="Malaysia",
        knowledge_as_of="2026-05-20",
        confidence_threshold=0.8,
        rate_limit=30,
    ),
    "malaysian-conveyancing-expert": DomainAgentCapability(
        skill_id="malaysian-conveyancing-expert",
        agent_name="malaysian-conveyancing-expert",
        agent_id="ag_malaysian-conveyancing-expert",
        package="app.agents.legal_conveyancing",
        trigger_keywords=["conveyancing", "property", "SPA", "stamp duty", "CKHT", "transfer", "charge", "redemption", "e-Tanah", "memorandum of transfer"],
        primary_legislation=["National Land Code 1965", "Stamp Act 1949", "Housing Development Act 1966", "Strata Titles Act 1985"],
        description="Expert in Malaysian conveyancing law and procedure. Provides guidance on property transactions, SPA, loan documentation, stamping, CKHT, land office registration, redemption, and compliance.",
        depends_on=["legal-retrieve", "legal-validate"],
        requires_redact_before_llm=True,
        requires_validate_before_draft=True,
        jurisdiction="Malaysia",
        knowledge_as_of="2026-05-20",
        confidence_threshold=0.75,
        rate_limit=30,
    ),
}


# Backward-compatible aliases for legacy/short IDs used in older routing.
DOMAIN_ALIASES: dict[str, str] = {
    "legal-adr": "malaysian-adr-expert",
    "legal-arbitration": "malaysian-arbitration-nonparty-expert",
    "legal-banking": "malaysian-banking-finance-expert",
    "legal-civil-litigation": "malaysian-civil-litigation-expert",
    "legal-company": "malaysian-company-law-expert",
    "legal-contract": "malaysian-contract-law-expert",
    "legal-criminal-procedure": "malaysian-criminal-procedure-expert",
    "legal-cyber": "malaysian-cyber-law-expert",
    "legal-digital-assets": "malaysian-digital-assets-expert",
    "legal-employment": "malaysian-employment-expert",
    "legal-environmental": "malaysian-environmental-law-expert",
    "legal-environment-law": "malaysian-environmental-law-expert",
    "legal-esg": "malaysian-esg-expert",
    "legal-ethics": "malaysian-legal-ethics-expert",
    "legal-evidence": "malaysian-evidence-law-expert",
    "legal-family": "malaysian-family-law-expert",
    "legal-human-rights": "malaysian-human-rights-expert",
    "legal-intellectual-property": "malaysian-intellectual-property-expert",
    "legal-privacy-domain": "legal-privacy-domain",
    "legal-probate": "malaysian-probate-estate-expert",
    "legal-tort": "legal-tort-law",
    "legal-conveyancing": "malaysian-conveyancing-expert",
}


def resolve_domain_skill_id(skill_id: str) -> str:
    """Resolve legacy alias to canonical domain skill ID."""
    if skill_id in DOMAIN_AGENTS:
        return skill_id
    return DOMAIN_ALIASES.get(skill_id, skill_id)


def get_domain_agent(skill_id: str) -> DomainAgentCapability | None:
    return DOMAIN_AGENTS.get(resolve_domain_skill_id(skill_id))


def get_agent_by_keyword(query: str) -> str | None:
    lower_query = query.lower()
    for skill_id, capability in DOMAIN_AGENTS.items():
        for keyword in capability.trigger_keywords:
            if keyword.lower() in lower_query:
                return skill_id
    return None


def get_dependencies(skill_id: str) -> list[str]:
    capability = get_domain_agent(skill_id)
    return list(capability.depends_on) if capability else []


def list_domain_agents() -> list[DomainAgentCapability]:
    return list(DOMAIN_AGENTS.values())

