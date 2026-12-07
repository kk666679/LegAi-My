# Agent types
from app.agents.base import Action, ActionSpace, AgentResult, LegalAgent, Severity
from app.agents.citation_verifier import CitationVerifier

# Domain agents
from app.agents.domain import (
    BaseDomainInputSchema,
    BaseDomainOutputSchema,
    CitationContext,
    CitationOutput,
    CitationStatusEnum,
    DomainAgentOutputSchema,
    DomainSkillAgent,
    JurisdictionEnum,
    PropertyTypeEnum,
    TransactionTypeEnum,
)
from app.agents.domain import (
    ConveyancingInputSchema as DomainConveyancingInputSchema,
)
from app.agents.domain_registry import (
    DOMAIN_AGENTS,
    DomainAgentCapability,
    get_agent_by_keyword,
    get_dependencies,
    get_domain_agent,
    list_domain_agents,
    resolve_domain_skill_id,
)

# Master agent
from app.agents.legal_adr import MalaysianAdrExpertAgent, MalaysianAdrExpertInput, MalaysianAdrExpertOutput
from app.agents.legal_analyse import LegalAnalyseAgent, LegalAnalyseInput, LegalAnalyseOutput
from app.agents.legal_arbitration_nonparty import (
    MalaysianArbitrationNonpartyExpertAgent,
    MalaysianArbitrationNonpartyExpertInput,
    MalaysianArbitrationNonpartyExpertOutput,
)
from app.agents.legal_audit import LegalAuditAgent, LegalAuditInput, LegalAuditOutput
from app.agents.legal_banking_finance import (
    MalaysianBankingFinanceExpertAgent,
    MalaysianBankingFinanceExpertInput,
    MalaysianBankingFinanceExpertOutput,
)
from app.agents.legal_civil_litigation import (
    MalaysianCivilLitigationExpertAgent,
    MalaysianCivilLitigationExpertInput,
    MalaysianCivilLitigationExpertOutput,
)
from app.agents.legal_company_law import (
    MalaysianCompanyLawExpertAgent,
    MalaysianCompanyLawExpertInput,
    MalaysianCompanyLawExpertOutput,
)
from app.agents.legal_contract_law import (
    MalaysianContractLawExpertAgent,
    MalaysianContractLawExpertInput,
    MalaysianContractLawExpertOutput,
)
from app.agents.legal_conveyancing import (
    ConveyancingInputSchema,
    ConveyancingOutputSchema,
    LegalConveyancingAgent,
)
from app.agents.legal_criminal_procedure import (
    MalaysianCriminalProcedureExpertAgent,
    MalaysianCriminalProcedureExpertInput,
    MalaysianCriminalProcedureExpertOutput,
)
from app.agents.legal_cyber_law import (
    MalaysianCyberLawExpertAgent,
    MalaysianCyberLawExpertInput,
    MalaysianCyberLawExpertOutput,
)
from app.agents.legal_debate import LegalDebateAgent, LegalDebateInput, LegalDebateOutput
from app.agents.legal_digital_assets import (
    MalaysianDigitalAssetsExpertAgent,
    MalaysianDigitalAssetsExpertInput,
    MalaysianDigitalAssetsExpertOutput,
)

# Core agents (legacy - deprecated, use AgentRunner via AgentService)
from app.agents.legal_draft import LegalDraftAgent, LegalDraftInput, LegalDraftOutput
from app.agents.legal_employment import (
    MalaysianEmploymentExpertAgent,
    MalaysianEmploymentExpertInput,
    MalaysianEmploymentExpertOutput,
)
from app.agents.legal_environment_law import (
    MalaysianEnvironmentalLawExpertAgent,
    MalaysianEnvironmentalLawExpertInput,
    MalaysianEnvironmentalLawExpertOutput,
)
from app.agents.legal_esg import MalaysianEsgExpertAgent, MalaysianEsgExpertInput, MalaysianEsgExpertOutput
from app.agents.legal_ethics_expert import (
    MalaysianLegalEthicsExpertAgent,
    MalaysianLegalEthicsExpertInput,
    MalaysianLegalEthicsExpertOutput,
)
from app.agents.legal_evidence_law import (
    MalaysianEvidenceLawExpertAgent,
    MalaysianEvidenceLawExpertInput,
    MalaysianEvidenceLawExpertOutput,
)
from app.agents.legal_family_law import (
    MalaysianFamilyLawExpertAgent,
    MalaysianFamilyLawExpertInput,
    MalaysianFamilyLawExpertOutput,
)
from app.agents.legal_human_rights import (
    MalaysianHumanRightsExpertAgent,
    MalaysianHumanRightsExpertInput,
    MalaysianHumanRightsExpertOutput,
)
from app.agents.legal_index import LegalIndexAgent, LegalIndexInput, LegalIndexOutput
from app.agents.legal_intellectual_property import (
    MalaysianIntellectualPropertyExpertAgent,
    MalaysianIntellectualPropertyExpertInput,
    MalaysianIntellectualPropertyExpertOutput,
)
from app.agents.legal_monitor import LegalMonitorAgent, LegalMonitorInput, LegalMonitorOutput
from app.agents.legal_orchestrate import (
    LegalOrchestrateAgent,
    LegalOrchestrateInput,
    LegalOrchestrateOutput,
)
from app.agents.legal_privacy import LegalPrivacyAgent, LegalPrivacyInput, LegalPrivacyOutput
from app.agents.legal_privacy_domain import (
    LegalPrivacyDomainAgent,
    LegalPrivacyDomainInput,
    LegalPrivacyDomainOutput,
)
from app.agents.legal_probate_estate import (
    MalaysianProbateEstateExpertAgent,
    MalaysianProbateEstateExpertInput,
    MalaysianProbateEstateExpertOutput,
)
from app.agents.legal_retrieve import LegalRetrieveAgent, LegalRetrieveInput, LegalRetrieveOutput
from app.agents.legal_test import LegalTestAgent, LegalTestInput, LegalTestOutput
from app.agents.legal_tort_law import LegalTortLawAgent, LegalTortLawInput, LegalTortLawOutput
from app.agents.legal_validate import LegalValidateAgent, LegalValidateInput, LegalValidateOutput
from app.agents.master import MasterAgent, MasterInput, MasterOutput
from app.agents.registry import AgentConfig, get_agent_config, get_available_agent_types

# Runner framework
from app.agents.runner import AgentRunner, ToolRegistry, ToolSchema
from app.agents.skill_loader import Skill, SkillRegistry, load_skills, skill_registry

__all__ = [
    # Base
    "LegalAgent",
    "Severity",
    "AgentResult",
    "Action",
    "ActionSpace",
    "CitationVerifier",
    "get_available_agent_types",
    "get_agent_config",
    "AgentConfig",
    "Skill",
    "SkillRegistry",
    "skill_registry",
    "load_skills",
    # Core agents (legacy)
    "LegalDraftAgent",
    "LegalDraftInput",
    "LegalDraftOutput",
    "LegalRetrieveAgent",
    "LegalRetrieveInput",
    "LegalRetrieveOutput",
    "LegalAnalyseAgent",
    "LegalAnalyseInput",
    "LegalAnalyseOutput",
    "LegalValidateAgent",
    "LegalValidateInput",
    "LegalValidateOutput",
    "LegalDebateAgent",
    "LegalDebateInput",
    "LegalDebateOutput",
    "LegalPrivacyAgent",
    "LegalPrivacyInput",
    "LegalPrivacyOutput",
    "LegalAuditAgent",
    "LegalAuditInput",
    "LegalAuditOutput",
    "LegalOrchestrateAgent",
    "LegalOrchestrateInput",
    "LegalOrchestrateOutput",
    "LegalMonitorAgent",
    "LegalMonitorInput",
    "LegalMonitorOutput",
    "LegalIndexAgent",
    "LegalIndexInput",
    "LegalIndexOutput",
    "LegalTestAgent",
    "LegalTestInput",
    "LegalTestOutput",
    "LegalConveyancingAgent",
    "ConveyancingInputSchema",
    "ConveyancingOutputSchema",
    # Domain
    "DomainSkillAgent",
    "BaseDomainInputSchema",
    "BaseDomainOutputSchema",
    "DomainAgentOutputSchema",
    "DomainConveyancingInputSchema",
    "CitationContext",
    "CitationOutput",
    "CitationStatusEnum",
    "JurisdictionEnum",
    "PropertyTypeEnum",
    "TransactionTypeEnum",
    "DOMAIN_AGENTS",
    "DomainAgentCapability",
    "get_domain_agent",
    "get_agent_by_keyword",
    "get_dependencies",
    "list_domain_agents",
    "resolve_domain_skill_id",
    # Master
    "MasterAgent",
    "MasterInput",
    "MasterOutput",
    # Domain agents (02_domains skills)
    "MalaysianAdrExpertAgent",
    "MalaysianAdrExpertInput",
    "MalaysianAdrExpertOutput",
    "MalaysianArbitrationNonpartyExpertAgent",
    "MalaysianArbitrationNonpartyExpertInput",
    "MalaysianArbitrationNonpartyExpertOutput",
    "MalaysianBankingFinanceExpertAgent",
    "MalaysianBankingFinanceExpertInput",
    "MalaysianBankingFinanceExpertOutput",
    "MalaysianCivilLitigationExpertAgent",
    "MalaysianCivilLitigationExpertInput",
    "MalaysianCivilLitigationExpertOutput",
    "MalaysianCompanyLawExpertAgent",
    "MalaysianCompanyLawExpertInput",
    "MalaysianCompanyLawExpertOutput",
    "MalaysianContractLawExpertAgent",
    "MalaysianContractLawExpertInput",
    "MalaysianContractLawExpertOutput",
    "MalaysianCriminalProcedureExpertAgent",
    "MalaysianCriminalProcedureExpertInput",
    "MalaysianCriminalProcedureExpertOutput",
    "MalaysianCyberLawExpertAgent",
    "MalaysianCyberLawExpertInput",
    "MalaysianCyberLawExpertOutput",
    "MalaysianDigitalAssetsExpertAgent",
    "MalaysianDigitalAssetsExpertInput",
    "MalaysianDigitalAssetsExpertOutput",
    "MalaysianEmploymentExpertAgent",
    "MalaysianEmploymentExpertInput",
    "MalaysianEmploymentExpertOutput",
    "MalaysianEnvironmentalLawExpertAgent",
    "MalaysianEnvironmentalLawExpertInput",
    "MalaysianEnvironmentalLawExpertOutput",
    "MalaysianEsgExpertAgent",
    "MalaysianEsgExpertInput",
    "MalaysianEsgExpertOutput",
    "MalaysianLegalEthicsExpertAgent",
    "MalaysianLegalEthicsExpertInput",
    "MalaysianLegalEthicsExpertOutput",
    "MalaysianEvidenceLawExpertAgent",
    "MalaysianEvidenceLawExpertInput",
    "MalaysianEvidenceLawExpertOutput",
    "MalaysianFamilyLawExpertAgent",
    "MalaysianFamilyLawExpertInput",
    "MalaysianFamilyLawExpertOutput",
    "MalaysianHumanRightsExpertAgent",
    "MalaysianHumanRightsExpertInput",
    "MalaysianHumanRightsExpertOutput",
    "MalaysianIntellectualPropertyExpertAgent",
    "MalaysianIntellectualPropertyExpertInput",
    "MalaysianIntellectualPropertyExpertOutput",
    "LegalPrivacyDomainAgent",
    "LegalPrivacyDomainInput",
    "LegalPrivacyDomainOutput",
    "MalaysianProbateEstateExpertAgent",
    "MalaysianProbateEstateExpertInput",
    "MalaysianProbateEstateExpertOutput",
    "LegalTortLawAgent",
    "LegalTortLawInput",
    "LegalTortLawOutput",
    # Runner
    "AgentRunner",
    "ToolRegistry",
    "ToolSchema",
]