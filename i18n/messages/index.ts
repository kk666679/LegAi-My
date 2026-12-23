import { DEFAULT_LOCALE, type Locale } from "../config/locales";
import { deepMerge } from "../utils/translation-utils";

type Tree = Record<string, unknown>;

// en
import m_en_analysis from "./en/analysis.json";
import m_en_auth from "./en/auth.json";
import m_en_automation from "./en/automation.json";
import m_en_billing from "./en/billing.json";
import m_en_byok from "./en/byok.json";
import m_en_clients from "./en/clients.json";
import m_en_common from "./en/common.json";
import m_en_contracts from "./en/contracts.json";
import m_en_dashboard from "./en/dashboard.json";
import m_en_disclaimer from "./en/disclaimer.json";
import m_en_documents from "./en/documents.json";
import m_en_governance from "./en/governance.json";
import m_en_hitl from "./en/hitl.json";
import m_en_legal from "./en/legal.json";
import m_en_matters from "./en/matters.json";
import m_en_nav from "./en/nav.json";
import m_en_notifications from "./en/notifications.json";
import m_en_settings from "./en/settings.json";
import m_en_sidebar from "./en/sidebar.json";
import m_en_topbar from "./en/topbar.json";
import m_en_users from "./en/users.json";

// ms
import m_ms_analysis from "./ms/analysis.json";
import m_ms_auth from "./ms/auth.json";
import m_ms_automation from "./ms/automation.json";
import m_ms_billing from "./ms/billing.json";
import m_ms_byok from "./ms/byok.json";
import m_ms_clients from "./ms/clients.json";
import m_ms_common from "./ms/common.json";
import m_ms_contracts from "./ms/contracts.json";
import m_ms_dashboard from "./ms/dashboard.json";
import m_ms_disclaimer from "./ms/disclaimer.json";
import m_ms_documents from "./ms/documents.json";
import m_ms_governance from "./ms/governance.json";
import m_ms_hitl from "./ms/hitl.json";
import m_ms_legal from "./ms/legal.json";
import m_ms_matters from "./ms/matters.json";
import m_ms_nav from "./ms/nav.json";
import m_ms_notifications from "./ms/notifications.json";
import m_ms_settings from "./ms/settings.json";
import m_ms_sidebar from "./ms/sidebar.json";
import m_ms_topbar from "./ms/topbar.json";
import m_ms_users from "./ms/users.json";

// id
import m_id_analysis from "./id/analysis.json";
import m_id_auth from "./id/auth.json";
import m_id_automation from "./id/automation.json";
import m_id_billing from "./id/billing.json";
import m_id_byok from "./id/byok.json";
import m_id_clients from "./id/clients.json";
import m_id_common from "./id/common.json";
import m_id_contracts from "./id/contracts.json";
import m_id_dashboard from "./id/dashboard.json";
import m_id_disclaimer from "./id/disclaimer.json";
import m_id_documents from "./id/documents.json";
import m_id_governance from "./id/governance.json";
import m_id_hitl from "./id/hitl.json";
import m_id_legal from "./id/legal.json";
import m_id_matters from "./id/matters.json";
import m_id_nav from "./id/nav.json";
import m_id_notifications from "./id/notifications.json";
import m_id_settings from "./id/settings.json";
import m_id_sidebar from "./id/sidebar.json";
import m_id_topbar from "./id/topbar.json";
import m_id_users from "./id/users.json";

// th
import m_th_analysis from "./th/analysis.json";
import m_th_auth from "./th/auth.json";
import m_th_automation from "./th/automation.json";
import m_th_billing from "./th/billing.json";
import m_th_byok from "./th/byok.json";
import m_th_clients from "./th/clients.json";
import m_th_common from "./th/common.json";
import m_th_contracts from "./th/contracts.json";
import m_th_dashboard from "./th/dashboard.json";
import m_th_disclaimer from "./th/disclaimer.json";
import m_th_documents from "./th/documents.json";
import m_th_governance from "./th/governance.json";
import m_th_hitl from "./th/hitl.json";
import m_th_legal from "./th/legal.json";
import m_th_matters from "./th/matters.json";
import m_th_nav from "./th/nav.json";
import m_th_notifications from "./th/notifications.json";
import m_th_settings from "./th/settings.json";
import m_th_sidebar from "./th/sidebar.json";
import m_th_topbar from "./th/topbar.json";
import m_th_users from "./th/users.json";

// vi
import m_vi_analysis from "./vi/analysis.json";
import m_vi_auth from "./vi/auth.json";
import m_vi_automation from "./vi/automation.json";
import m_vi_billing from "./vi/billing.json";
import m_vi_byok from "./vi/byok.json";
import m_vi_clients from "./vi/clients.json";
import m_vi_common from "./vi/common.json";
import m_vi_contracts from "./vi/contracts.json";
import m_vi_dashboard from "./vi/dashboard.json";
import m_vi_disclaimer from "./vi/disclaimer.json";
import m_vi_documents from "./vi/documents.json";
import m_vi_governance from "./vi/governance.json";
import m_vi_hitl from "./vi/hitl.json";
import m_vi_legal from "./vi/legal.json";
import m_vi_matters from "./vi/matters.json";
import m_vi_nav from "./vi/nav.json";
import m_vi_notifications from "./vi/notifications.json";
import m_vi_settings from "./vi/settings.json";
import m_vi_sidebar from "./vi/sidebar.json";
import m_vi_topbar from "./vi/topbar.json";
import m_vi_users from "./vi/users.json";

// tl
import m_tl_analysis from "./tl/analysis.json";
import m_tl_auth from "./tl/auth.json";
import m_tl_automation from "./tl/automation.json";
import m_tl_billing from "./tl/billing.json";
import m_tl_byok from "./tl/byok.json";
import m_tl_clients from "./tl/clients.json";
import m_tl_common from "./tl/common.json";
import m_tl_contracts from "./tl/contracts.json";
import m_tl_dashboard from "./tl/dashboard.json";
import m_tl_disclaimer from "./tl/disclaimer.json";
import m_tl_documents from "./tl/documents.json";
import m_tl_governance from "./tl/governance.json";
import m_tl_hitl from "./tl/hitl.json";
import m_tl_legal from "./tl/legal.json";
import m_tl_matters from "./tl/matters.json";
import m_tl_nav from "./tl/nav.json";
import m_tl_notifications from "./tl/notifications.json";
import m_tl_settings from "./tl/settings.json";
import m_tl_sidebar from "./tl/sidebar.json";
import m_tl_topbar from "./tl/topbar.json";
import m_tl_users from "./tl/users.json";

// km
import m_km_analysis from "./km/analysis.json";
import m_km_auth from "./km/auth.json";
import m_km_automation from "./km/automation.json";
import m_km_billing from "./km/billing.json";
import m_km_byok from "./km/byok.json";
import m_km_clients from "./km/clients.json";
import m_km_common from "./km/common.json";
import m_km_contracts from "./km/contracts.json";
import m_km_dashboard from "./km/dashboard.json";
import m_km_disclaimer from "./km/disclaimer.json";
import m_km_documents from "./km/documents.json";
import m_km_governance from "./km/governance.json";
import m_km_hitl from "./km/hitl.json";
import m_km_legal from "./km/legal.json";
import m_km_matters from "./km/matters.json";
import m_km_nav from "./km/nav.json";
import m_km_notifications from "./km/notifications.json";
import m_km_settings from "./km/settings.json";
import m_km_sidebar from "./km/sidebar.json";
import m_km_topbar from "./km/topbar.json";
import m_km_users from "./km/users.json";

// lo
import m_lo_analysis from "./lo/analysis.json";
import m_lo_auth from "./lo/auth.json";
import m_lo_automation from "./lo/automation.json";
import m_lo_billing from "./lo/billing.json";
import m_lo_byok from "./lo/byok.json";
import m_lo_clients from "./lo/clients.json";
import m_lo_common from "./lo/common.json";
import m_lo_contracts from "./lo/contracts.json";
import m_lo_dashboard from "./lo/dashboard.json";
import m_lo_disclaimer from "./lo/disclaimer.json";
import m_lo_documents from "./lo/documents.json";
import m_lo_governance from "./lo/governance.json";
import m_lo_hitl from "./lo/hitl.json";
import m_lo_legal from "./lo/legal.json";
import m_lo_matters from "./lo/matters.json";
import m_lo_nav from "./lo/nav.json";
import m_lo_notifications from "./lo/notifications.json";
import m_lo_settings from "./lo/settings.json";
import m_lo_sidebar from "./lo/sidebar.json";
import m_lo_topbar from "./lo/topbar.json";
import m_lo_users from "./lo/users.json";

// my
import m_my_analysis from "./my/analysis.json";
import m_my_auth from "./my/auth.json";
import m_my_automation from "./my/automation.json";
import m_my_billing from "./my/billing.json";
import m_my_byok from "./my/byok.json";
import m_my_clients from "./my/clients.json";
import m_my_common from "./my/common.json";
import m_my_contracts from "./my/contracts.json";
import m_my_dashboard from "./my/dashboard.json";
import m_my_disclaimer from "./my/disclaimer.json";
import m_my_documents from "./my/documents.json";
import m_my_governance from "./my/governance.json";
import m_my_hitl from "./my/hitl.json";
import m_my_legal from "./my/legal.json";
import m_my_matters from "./my/matters.json";
import m_my_nav from "./my/nav.json";
import m_my_notifications from "./my/notifications.json";
import m_my_settings from "./my/settings.json";
import m_my_sidebar from "./my/sidebar.json";
import m_my_topbar from "./my/topbar.json";
import m_my_users from "./my/users.json";

// bn
import m_bn_analysis from "./bn/analysis.json";
import m_bn_auth from "./bn/auth.json";
import m_bn_automation from "./bn/automation.json";
import m_bn_billing from "./bn/billing.json";
import m_bn_byok from "./bn/byok.json";
import m_bn_clients from "./bn/clients.json";
import m_bn_common from "./bn/common.json";
import m_bn_contracts from "./bn/contracts.json";
import m_bn_dashboard from "./bn/dashboard.json";
import m_bn_disclaimer from "./bn/disclaimer.json";
import m_bn_documents from "./bn/documents.json";
import m_bn_governance from "./bn/governance.json";
import m_bn_hitl from "./bn/hitl.json";
import m_bn_legal from "./bn/legal.json";
import m_bn_matters from "./bn/matters.json";
import m_bn_nav from "./bn/nav.json";
import m_bn_notifications from "./bn/notifications.json";
import m_bn_settings from "./bn/settings.json";
import m_bn_sidebar from "./bn/sidebar.json";
import m_bn_topbar from "./bn/topbar.json";
import m_bn_users from "./bn/users.json";

// jv
import m_jv_analysis from "./jv/analysis.json";
import m_jv_auth from "./jv/auth.json";
import m_jv_automation from "./jv/automation.json";
import m_jv_billing from "./jv/billing.json";
import m_jv_byok from "./jv/byok.json";
import m_jv_clients from "./jv/clients.json";
import m_jv_common from "./jv/common.json";
import m_jv_contracts from "./jv/contracts.json";
import m_jv_dashboard from "./jv/dashboard.json";
import m_jv_disclaimer from "./jv/disclaimer.json";
import m_jv_documents from "./jv/documents.json";
import m_jv_governance from "./jv/governance.json";
import m_jv_hitl from "./jv/hitl.json";
import m_jv_legal from "./jv/legal.json";
import m_jv_matters from "./jv/matters.json";
import m_jv_nav from "./jv/nav.json";
import m_jv_notifications from "./jv/notifications.json";
import m_jv_settings from "./jv/settings.json";
import m_jv_sidebar from "./jv/sidebar.json";
import m_jv_topbar from "./jv/topbar.json";
import m_jv_users from "./jv/users.json";

// zh-CN
import m_zh_CN_analysis from "./zh-CN/analysis.json";
import m_zh_CN_auth from "./zh-CN/auth.json";
import m_zh_CN_automation from "./zh-CN/automation.json";
import m_zh_CN_billing from "./zh-CN/billing.json";
import m_zh_CN_byok from "./zh-CN/byok.json";
import m_zh_CN_clients from "./zh-CN/clients.json";
import m_zh_CN_common from "./zh-CN/common.json";
import m_zh_CN_contracts from "./zh-CN/contracts.json";
import m_zh_CN_dashboard from "./zh-CN/dashboard.json";
import m_zh_CN_disclaimer from "./zh-CN/disclaimer.json";
import m_zh_CN_documents from "./zh-CN/documents.json";
import m_zh_CN_governance from "./zh-CN/governance.json";
import m_zh_CN_hitl from "./zh-CN/hitl.json";
import m_zh_CN_legal from "./zh-CN/legal.json";
import m_zh_CN_matters from "./zh-CN/matters.json";
import m_zh_CN_nav from "./zh-CN/nav.json";
import m_zh_CN_notifications from "./zh-CN/notifications.json";
import m_zh_CN_settings from "./zh-CN/settings.json";
import m_zh_CN_sidebar from "./zh-CN/sidebar.json";
import m_zh_CN_topbar from "./zh-CN/topbar.json";
import m_zh_CN_users from "./zh-CN/users.json";

// zh-TW
import m_zh_TW_analysis from "./zh-TW/analysis.json";
import m_zh_TW_auth from "./zh-TW/auth.json";
import m_zh_TW_automation from "./zh-TW/automation.json";
import m_zh_TW_billing from "./zh-TW/billing.json";
import m_zh_TW_byok from "./zh-TW/byok.json";
import m_zh_TW_clients from "./zh-TW/clients.json";
import m_zh_TW_common from "./zh-TW/common.json";
import m_zh_TW_contracts from "./zh-TW/contracts.json";
import m_zh_TW_dashboard from "./zh-TW/dashboard.json";
import m_zh_TW_disclaimer from "./zh-TW/disclaimer.json";
import m_zh_TW_documents from "./zh-TW/documents.json";
import m_zh_TW_governance from "./zh-TW/governance.json";
import m_zh_TW_hitl from "./zh-TW/hitl.json";
import m_zh_TW_legal from "./zh-TW/legal.json";
import m_zh_TW_matters from "./zh-TW/matters.json";
import m_zh_TW_nav from "./zh-TW/nav.json";
import m_zh_TW_notifications from "./zh-TW/notifications.json";
import m_zh_TW_settings from "./zh-TW/settings.json";
import m_zh_TW_sidebar from "./zh-TW/sidebar.json";
import m_zh_TW_topbar from "./zh-TW/topbar.json";
import m_zh_TW_users from "./zh-TW/users.json";

// ar
import m_ar_analysis from "./ar/analysis.json";
import m_ar_auth from "./ar/auth.json";
import m_ar_automation from "./ar/automation.json";
import m_ar_billing from "./ar/billing.json";
import m_ar_byok from "./ar/byok.json";
import m_ar_clients from "./ar/clients.json";
import m_ar_common from "./ar/common.json";
import m_ar_contracts from "./ar/contracts.json";
import m_ar_dashboard from "./ar/dashboard.json";
import m_ar_disclaimer from "./ar/disclaimer.json";
import m_ar_documents from "./ar/documents.json";
import m_ar_governance from "./ar/governance.json";
import m_ar_hitl from "./ar/hitl.json";
import m_ar_legal from "./ar/legal.json";
import m_ar_matters from "./ar/matters.json";
import m_ar_nav from "./ar/nav.json";
import m_ar_notifications from "./ar/notifications.json";
import m_ar_settings from "./ar/settings.json";
import m_ar_sidebar from "./ar/sidebar.json";
import m_ar_topbar from "./ar/topbar.json";
import m_ar_users from "./ar/users.json";

// ja
import m_ja_analysis from "./ja/analysis.json";
import m_ja_auth from "./ja/auth.json";
import m_ja_automation from "./ja/automation.json";
import m_ja_billing from "./ja/billing.json";
import m_ja_byok from "./ja/byok.json";
import m_ja_clients from "./ja/clients.json";
import m_ja_common from "./ja/common.json";
import m_ja_contracts from "./ja/contracts.json";
import m_ja_dashboard from "./ja/dashboard.json";
import m_ja_disclaimer from "./ja/disclaimer.json";
import m_ja_documents from "./ja/documents.json";
import m_ja_governance from "./ja/governance.json";
import m_ja_hitl from "./ja/hitl.json";
import m_ja_legal from "./ja/legal.json";
import m_ja_matters from "./ja/matters.json";
import m_ja_nav from "./ja/nav.json";
import m_ja_notifications from "./ja/notifications.json";
import m_ja_settings from "./ja/settings.json";
import m_ja_sidebar from "./ja/sidebar.json";
import m_ja_topbar from "./ja/topbar.json";
import m_ja_users from "./ja/users.json";

// ko
import m_ko_analysis from "./ko/analysis.json";
import m_ko_auth from "./ko/auth.json";
import m_ko_automation from "./ko/automation.json";
import m_ko_billing from "./ko/billing.json";
import m_ko_byok from "./ko/byok.json";
import m_ko_clients from "./ko/clients.json";
import m_ko_common from "./ko/common.json";
import m_ko_contracts from "./ko/contracts.json";
import m_ko_dashboard from "./ko/dashboard.json";
import m_ko_disclaimer from "./ko/disclaimer.json";
import m_ko_documents from "./ko/documents.json";
import m_ko_governance from "./ko/governance.json";
import m_ko_hitl from "./ko/hitl.json";
import m_ko_legal from "./ko/legal.json";
import m_ko_matters from "./ko/matters.json";
import m_ko_nav from "./ko/nav.json";
import m_ko_notifications from "./ko/notifications.json";
import m_ko_settings from "./ko/settings.json";
import m_ko_sidebar from "./ko/sidebar.json";
import m_ko_topbar from "./ko/topbar.json";
import m_ko_users from "./ko/users.json";

// fr
import m_fr_analysis from "./fr/analysis.json";
import m_fr_auth from "./fr/auth.json";
import m_fr_automation from "./fr/automation.json";
import m_fr_billing from "./fr/billing.json";
import m_fr_byok from "./fr/byok.json";
import m_fr_clients from "./fr/clients.json";
import m_fr_common from "./fr/common.json";
import m_fr_contracts from "./fr/contracts.json";
import m_fr_dashboard from "./fr/dashboard.json";
import m_fr_disclaimer from "./fr/disclaimer.json";
import m_fr_documents from "./fr/documents.json";
import m_fr_governance from "./fr/governance.json";
import m_fr_hitl from "./fr/hitl.json";
import m_fr_legal from "./fr/legal.json";
import m_fr_matters from "./fr/matters.json";
import m_fr_nav from "./fr/nav.json";
import m_fr_notifications from "./fr/notifications.json";
import m_fr_settings from "./fr/settings.json";
import m_fr_sidebar from "./fr/sidebar.json";
import m_fr_topbar from "./fr/topbar.json";
import m_fr_users from "./fr/users.json";

// es
import m_es_analysis from "./es/analysis.json";
import m_es_auth from "./es/auth.json";
import m_es_automation from "./es/automation.json";
import m_es_billing from "./es/billing.json";
import m_es_byok from "./es/byok.json";
import m_es_clients from "./es/clients.json";
import m_es_common from "./es/common.json";
import m_es_contracts from "./es/contracts.json";
import m_es_dashboard from "./es/dashboard.json";
import m_es_disclaimer from "./es/disclaimer.json";
import m_es_documents from "./es/documents.json";
import m_es_governance from "./es/governance.json";
import m_es_hitl from "./es/hitl.json";
import m_es_legal from "./es/legal.json";
import m_es_matters from "./es/matters.json";
import m_es_nav from "./es/nav.json";
import m_es_notifications from "./es/notifications.json";
import m_es_settings from "./es/settings.json";
import m_es_sidebar from "./es/sidebar.json";
import m_es_topbar from "./es/topbar.json";
import m_es_users from "./es/users.json";

const EN: Record<string, Tree> = {
  "analysis": m_en_analysis as unknown as Tree,
  "auth": m_en_auth as unknown as Tree,
  "automation": m_en_automation as unknown as Tree,
  "billing": m_en_billing as unknown as Tree,
  "byok": m_en_byok as unknown as Tree,
  "clients": m_en_clients as unknown as Tree,
  "common": m_en_common as unknown as Tree,
  "contracts": m_en_contracts as unknown as Tree,
  "dashboard": m_en_dashboard as unknown as Tree,
  "disclaimer": m_en_disclaimer as unknown as Tree,
  "documents": m_en_documents as unknown as Tree,
  "governance": m_en_governance as unknown as Tree,
  "hitl": m_en_hitl as unknown as Tree,
  "legal": m_en_legal as unknown as Tree,
  "matters": m_en_matters as unknown as Tree,
  "nav": m_en_nav as unknown as Tree,
  "notifications": m_en_notifications as unknown as Tree,
  "settings": m_en_settings as unknown as Tree,
  "sidebar": m_en_sidebar as unknown as Tree,
  "topbar": m_en_topbar as unknown as Tree,
  "users": m_en_users as unknown as Tree,
};

const MS: Record<string, Tree> = {
  "analysis": m_ms_analysis as unknown as Tree,
  "auth": m_ms_auth as unknown as Tree,
  "automation": m_ms_automation as unknown as Tree,
  "billing": m_ms_billing as unknown as Tree,
  "byok": m_ms_byok as unknown as Tree,
  "clients": m_ms_clients as unknown as Tree,
  "common": m_ms_common as unknown as Tree,
  "contracts": m_ms_contracts as unknown as Tree,
  "dashboard": m_ms_dashboard as unknown as Tree,
  "disclaimer": m_ms_disclaimer as unknown as Tree,
  "documents": m_ms_documents as unknown as Tree,
  "governance": m_ms_governance as unknown as Tree,
  "hitl": m_ms_hitl as unknown as Tree,
  "legal": m_ms_legal as unknown as Tree,
  "matters": m_ms_matters as unknown as Tree,
  "nav": m_ms_nav as unknown as Tree,
  "notifications": m_ms_notifications as unknown as Tree,
  "settings": m_ms_settings as unknown as Tree,
  "sidebar": m_ms_sidebar as unknown as Tree,
  "topbar": m_ms_topbar as unknown as Tree,
  "users": m_ms_users as unknown as Tree,
};

const ID: Record<string, Tree> = {
  "analysis": m_id_analysis as unknown as Tree,
  "auth": m_id_auth as unknown as Tree,
  "automation": m_id_automation as unknown as Tree,
  "billing": m_id_billing as unknown as Tree,
  "byok": m_id_byok as unknown as Tree,
  "clients": m_id_clients as unknown as Tree,
  "common": m_id_common as unknown as Tree,
  "contracts": m_id_contracts as unknown as Tree,
  "dashboard": m_id_dashboard as unknown as Tree,
  "disclaimer": m_id_disclaimer as unknown as Tree,
  "documents": m_id_documents as unknown as Tree,
  "governance": m_id_governance as unknown as Tree,
  "hitl": m_id_hitl as unknown as Tree,
  "legal": m_id_legal as unknown as Tree,
  "matters": m_id_matters as unknown as Tree,
  "nav": m_id_nav as unknown as Tree,
  "notifications": m_id_notifications as unknown as Tree,
  "settings": m_id_settings as unknown as Tree,
  "sidebar": m_id_sidebar as unknown as Tree,
  "topbar": m_id_topbar as unknown as Tree,
  "users": m_id_users as unknown as Tree,
};

const TH: Record<string, Tree> = {
  "analysis": m_th_analysis as unknown as Tree,
  "auth": m_th_auth as unknown as Tree,
  "automation": m_th_automation as unknown as Tree,
  "billing": m_th_billing as unknown as Tree,
  "byok": m_th_byok as unknown as Tree,
  "clients": m_th_clients as unknown as Tree,
  "common": m_th_common as unknown as Tree,
  "contracts": m_th_contracts as unknown as Tree,
  "dashboard": m_th_dashboard as unknown as Tree,
  "disclaimer": m_th_disclaimer as unknown as Tree,
  "documents": m_th_documents as unknown as Tree,
  "governance": m_th_governance as unknown as Tree,
  "hitl": m_th_hitl as unknown as Tree,
  "legal": m_th_legal as unknown as Tree,
  "matters": m_th_matters as unknown as Tree,
  "nav": m_th_nav as unknown as Tree,
  "notifications": m_th_notifications as unknown as Tree,
  "settings": m_th_settings as unknown as Tree,
  "sidebar": m_th_sidebar as unknown as Tree,
  "topbar": m_th_topbar as unknown as Tree,
  "users": m_th_users as unknown as Tree,
};

const VI: Record<string, Tree> = {
  "analysis": m_vi_analysis as unknown as Tree,
  "auth": m_vi_auth as unknown as Tree,
  "automation": m_vi_automation as unknown as Tree,
  "billing": m_vi_billing as unknown as Tree,
  "byok": m_vi_byok as unknown as Tree,
  "clients": m_vi_clients as unknown as Tree,
  "common": m_vi_common as unknown as Tree,
  "contracts": m_vi_contracts as unknown as Tree,
  "dashboard": m_vi_dashboard as unknown as Tree,
  "disclaimer": m_vi_disclaimer as unknown as Tree,
  "documents": m_vi_documents as unknown as Tree,
  "governance": m_vi_governance as unknown as Tree,
  "hitl": m_vi_hitl as unknown as Tree,
  "legal": m_vi_legal as unknown as Tree,
  "matters": m_vi_matters as unknown as Tree,
  "nav": m_vi_nav as unknown as Tree,
  "notifications": m_vi_notifications as unknown as Tree,
  "settings": m_vi_settings as unknown as Tree,
  "sidebar": m_vi_sidebar as unknown as Tree,
  "topbar": m_vi_topbar as unknown as Tree,
  "users": m_vi_users as unknown as Tree,
};

const TL: Record<string, Tree> = {
  "analysis": m_tl_analysis as unknown as Tree,
  "auth": m_tl_auth as unknown as Tree,
  "automation": m_tl_automation as unknown as Tree,
  "billing": m_tl_billing as unknown as Tree,
  "byok": m_tl_byok as unknown as Tree,
  "clients": m_tl_clients as unknown as Tree,
  "common": m_tl_common as unknown as Tree,
  "contracts": m_tl_contracts as unknown as Tree,
  "dashboard": m_tl_dashboard as unknown as Tree,
  "disclaimer": m_tl_disclaimer as unknown as Tree,
  "documents": m_tl_documents as unknown as Tree,
  "governance": m_tl_governance as unknown as Tree,
  "hitl": m_tl_hitl as unknown as Tree,
  "legal": m_tl_legal as unknown as Tree,
  "matters": m_tl_matters as unknown as Tree,
  "nav": m_tl_nav as unknown as Tree,
  "notifications": m_tl_notifications as unknown as Tree,
  "settings": m_tl_settings as unknown as Tree,
  "sidebar": m_tl_sidebar as unknown as Tree,
  "topbar": m_tl_topbar as unknown as Tree,
  "users": m_tl_users as unknown as Tree,
};

const KM: Record<string, Tree> = {
  "analysis": m_km_analysis as unknown as Tree,
  "auth": m_km_auth as unknown as Tree,
  "automation": m_km_automation as unknown as Tree,
  "billing": m_km_billing as unknown as Tree,
  "byok": m_km_byok as unknown as Tree,
  "clients": m_km_clients as unknown as Tree,
  "common": m_km_common as unknown as Tree,
  "contracts": m_km_contracts as unknown as Tree,
  "dashboard": m_km_dashboard as unknown as Tree,
  "disclaimer": m_km_disclaimer as unknown as Tree,
  "documents": m_km_documents as unknown as Tree,
  "governance": m_km_governance as unknown as Tree,
  "hitl": m_km_hitl as unknown as Tree,
  "legal": m_km_legal as unknown as Tree,
  "matters": m_km_matters as unknown as Tree,
  "nav": m_km_nav as unknown as Tree,
  "notifications": m_km_notifications as unknown as Tree,
  "settings": m_km_settings as unknown as Tree,
  "sidebar": m_km_sidebar as unknown as Tree,
  "topbar": m_km_topbar as unknown as Tree,
  "users": m_km_users as unknown as Tree,
};

const LO: Record<string, Tree> = {
  "analysis": m_lo_analysis as unknown as Tree,
  "auth": m_lo_auth as unknown as Tree,
  "automation": m_lo_automation as unknown as Tree,
  "billing": m_lo_billing as unknown as Tree,
  "byok": m_lo_byok as unknown as Tree,
  "clients": m_lo_clients as unknown as Tree,
  "common": m_lo_common as unknown as Tree,
  "contracts": m_lo_contracts as unknown as Tree,
  "dashboard": m_lo_dashboard as unknown as Tree,
  "disclaimer": m_lo_disclaimer as unknown as Tree,
  "documents": m_lo_documents as unknown as Tree,
  "governance": m_lo_governance as unknown as Tree,
  "hitl": m_lo_hitl as unknown as Tree,
  "legal": m_lo_legal as unknown as Tree,
  "matters": m_lo_matters as unknown as Tree,
  "nav": m_lo_nav as unknown as Tree,
  "notifications": m_lo_notifications as unknown as Tree,
  "settings": m_lo_settings as unknown as Tree,
  "sidebar": m_lo_sidebar as unknown as Tree,
  "topbar": m_lo_topbar as unknown as Tree,
  "users": m_lo_users as unknown as Tree,
};

const MY: Record<string, Tree> = {
  "analysis": m_my_analysis as unknown as Tree,
  "auth": m_my_auth as unknown as Tree,
  "automation": m_my_automation as unknown as Tree,
  "billing": m_my_billing as unknown as Tree,
  "byok": m_my_byok as unknown as Tree,
  "clients": m_my_clients as unknown as Tree,
  "common": m_my_common as unknown as Tree,
  "contracts": m_my_contracts as unknown as Tree,
  "dashboard": m_my_dashboard as unknown as Tree,
  "disclaimer": m_my_disclaimer as unknown as Tree,
  "documents": m_my_documents as unknown as Tree,
  "governance": m_my_governance as unknown as Tree,
  "hitl": m_my_hitl as unknown as Tree,
  "legal": m_my_legal as unknown as Tree,
  "matters": m_my_matters as unknown as Tree,
  "nav": m_my_nav as unknown as Tree,
  "notifications": m_my_notifications as unknown as Tree,
  "settings": m_my_settings as unknown as Tree,
  "sidebar": m_my_sidebar as unknown as Tree,
  "topbar": m_my_topbar as unknown as Tree,
  "users": m_my_users as unknown as Tree,
};

const BN: Record<string, Tree> = {
  "analysis": m_bn_analysis as unknown as Tree,
  "auth": m_bn_auth as unknown as Tree,
  "automation": m_bn_automation as unknown as Tree,
  "billing": m_bn_billing as unknown as Tree,
  "byok": m_bn_byok as unknown as Tree,
  "clients": m_bn_clients as unknown as Tree,
  "common": m_bn_common as unknown as Tree,
  "contracts": m_bn_contracts as unknown as Tree,
  "dashboard": m_bn_dashboard as unknown as Tree,
  "disclaimer": m_bn_disclaimer as unknown as Tree,
  "documents": m_bn_documents as unknown as Tree,
  "governance": m_bn_governance as unknown as Tree,
  "hitl": m_bn_hitl as unknown as Tree,
  "legal": m_bn_legal as unknown as Tree,
  "matters": m_bn_matters as unknown as Tree,
  "nav": m_bn_nav as unknown as Tree,
  "notifications": m_bn_notifications as unknown as Tree,
  "settings": m_bn_settings as unknown as Tree,
  "sidebar": m_bn_sidebar as unknown as Tree,
  "topbar": m_bn_topbar as unknown as Tree,
  "users": m_bn_users as unknown as Tree,
};

const JV: Record<string, Tree> = {
  "analysis": m_jv_analysis as unknown as Tree,
  "auth": m_jv_auth as unknown as Tree,
  "automation": m_jv_automation as unknown as Tree,
  "billing": m_jv_billing as unknown as Tree,
  "byok": m_jv_byok as unknown as Tree,
  "clients": m_jv_clients as unknown as Tree,
  "common": m_jv_common as unknown as Tree,
  "contracts": m_jv_contracts as unknown as Tree,
  "dashboard": m_jv_dashboard as unknown as Tree,
  "disclaimer": m_jv_disclaimer as unknown as Tree,
  "documents": m_jv_documents as unknown as Tree,
  "governance": m_jv_governance as unknown as Tree,
  "hitl": m_jv_hitl as unknown as Tree,
  "legal": m_jv_legal as unknown as Tree,
  "matters": m_jv_matters as unknown as Tree,
  "nav": m_jv_nav as unknown as Tree,
  "notifications": m_jv_notifications as unknown as Tree,
  "settings": m_jv_settings as unknown as Tree,
  "sidebar": m_jv_sidebar as unknown as Tree,
  "topbar": m_jv_topbar as unknown as Tree,
  "users": m_jv_users as unknown as Tree,
};

const ZH_CN: Record<string, Tree> = {
  "analysis": m_zh_CN_analysis as unknown as Tree,
  "auth": m_zh_CN_auth as unknown as Tree,
  "automation": m_zh_CN_automation as unknown as Tree,
  "billing": m_zh_CN_billing as unknown as Tree,
  "byok": m_zh_CN_byok as unknown as Tree,
  "clients": m_zh_CN_clients as unknown as Tree,
  "common": m_zh_CN_common as unknown as Tree,
  "contracts": m_zh_CN_contracts as unknown as Tree,
  "dashboard": m_zh_CN_dashboard as unknown as Tree,
  "disclaimer": m_zh_CN_disclaimer as unknown as Tree,
  "documents": m_zh_CN_documents as unknown as Tree,
  "governance": m_zh_CN_governance as unknown as Tree,
  "hitl": m_zh_CN_hitl as unknown as Tree,
  "legal": m_zh_CN_legal as unknown as Tree,
  "matters": m_zh_CN_matters as unknown as Tree,
  "nav": m_zh_CN_nav as unknown as Tree,
  "notifications": m_zh_CN_notifications as unknown as Tree,
  "settings": m_zh_CN_settings as unknown as Tree,
  "sidebar": m_zh_CN_sidebar as unknown as Tree,
  "topbar": m_zh_CN_topbar as unknown as Tree,
  "users": m_zh_CN_users as unknown as Tree,
};

const ZH_TW: Record<string, Tree> = {
  "analysis": m_zh_TW_analysis as unknown as Tree,
  "auth": m_zh_TW_auth as unknown as Tree,
  "automation": m_zh_TW_automation as unknown as Tree,
  "billing": m_zh_TW_billing as unknown as Tree,
  "byok": m_zh_TW_byok as unknown as Tree,
  "clients": m_zh_TW_clients as unknown as Tree,
  "common": m_zh_TW_common as unknown as Tree,
  "contracts": m_zh_TW_contracts as unknown as Tree,
  "dashboard": m_zh_TW_dashboard as unknown as Tree,
  "disclaimer": m_zh_TW_disclaimer as unknown as Tree,
  "documents": m_zh_TW_documents as unknown as Tree,
  "governance": m_zh_TW_governance as unknown as Tree,
  "hitl": m_zh_TW_hitl as unknown as Tree,
  "legal": m_zh_TW_legal as unknown as Tree,
  "matters": m_zh_TW_matters as unknown as Tree,
  "nav": m_zh_TW_nav as unknown as Tree,
  "notifications": m_zh_TW_notifications as unknown as Tree,
  "settings": m_zh_TW_settings as unknown as Tree,
  "sidebar": m_zh_TW_sidebar as unknown as Tree,
  "topbar": m_zh_TW_topbar as unknown as Tree,
  "users": m_zh_TW_users as unknown as Tree,
};

const AR: Record<string, Tree> = {
  "analysis": m_ar_analysis as unknown as Tree,
  "auth": m_ar_auth as unknown as Tree,
  "automation": m_ar_automation as unknown as Tree,
  "billing": m_ar_billing as unknown as Tree,
  "byok": m_ar_byok as unknown as Tree,
  "clients": m_ar_clients as unknown as Tree,
  "common": m_ar_common as unknown as Tree,
  "contracts": m_ar_contracts as unknown as Tree,
  "dashboard": m_ar_dashboard as unknown as Tree,
  "disclaimer": m_ar_disclaimer as unknown as Tree,
  "documents": m_ar_documents as unknown as Tree,
  "governance": m_ar_governance as unknown as Tree,
  "hitl": m_ar_hitl as unknown as Tree,
  "legal": m_ar_legal as unknown as Tree,
  "matters": m_ar_matters as unknown as Tree,
  "nav": m_ar_nav as unknown as Tree,
  "notifications": m_ar_notifications as unknown as Tree,
  "settings": m_ar_settings as unknown as Tree,
  "sidebar": m_ar_sidebar as unknown as Tree,
  "topbar": m_ar_topbar as unknown as Tree,
  "users": m_ar_users as unknown as Tree,
};

const JA: Record<string, Tree> = {
  "analysis": m_ja_analysis as unknown as Tree,
  "auth": m_ja_auth as unknown as Tree,
  "automation": m_ja_automation as unknown as Tree,
  "billing": m_ja_billing as unknown as Tree,
  "byok": m_ja_byok as unknown as Tree,
  "clients": m_ja_clients as unknown as Tree,
  "common": m_ja_common as unknown as Tree,
  "contracts": m_ja_contracts as unknown as Tree,
  "dashboard": m_ja_dashboard as unknown as Tree,
  "disclaimer": m_ja_disclaimer as unknown as Tree,
  "documents": m_ja_documents as unknown as Tree,
  "governance": m_ja_governance as unknown as Tree,
  "hitl": m_ja_hitl as unknown as Tree,
  "legal": m_ja_legal as unknown as Tree,
  "matters": m_ja_matters as unknown as Tree,
  "nav": m_ja_nav as unknown as Tree,
  "notifications": m_ja_notifications as unknown as Tree,
  "settings": m_ja_settings as unknown as Tree,
  "sidebar": m_ja_sidebar as unknown as Tree,
  "topbar": m_ja_topbar as unknown as Tree,
  "users": m_ja_users as unknown as Tree,
};

const KO: Record<string, Tree> = {
  "analysis": m_ko_analysis as unknown as Tree,
  "auth": m_ko_auth as unknown as Tree,
  "automation": m_ko_automation as unknown as Tree,
  "billing": m_ko_billing as unknown as Tree,
  "byok": m_ko_byok as unknown as Tree,
  "clients": m_ko_clients as unknown as Tree,
  "common": m_ko_common as unknown as Tree,
  "contracts": m_ko_contracts as unknown as Tree,
  "dashboard": m_ko_dashboard as unknown as Tree,
  "disclaimer": m_ko_disclaimer as unknown as Tree,
  "documents": m_ko_documents as unknown as Tree,
  "governance": m_ko_governance as unknown as Tree,
  "hitl": m_ko_hitl as unknown as Tree,
  "legal": m_ko_legal as unknown as Tree,
  "matters": m_ko_matters as unknown as Tree,
  "nav": m_ko_nav as unknown as Tree,
  "notifications": m_ko_notifications as unknown as Tree,
  "settings": m_ko_settings as unknown as Tree,
  "sidebar": m_ko_sidebar as unknown as Tree,
  "topbar": m_ko_topbar as unknown as Tree,
  "users": m_ko_users as unknown as Tree,
};

const FR: Record<string, Tree> = {
  "analysis": m_fr_analysis as unknown as Tree,
  "auth": m_fr_auth as unknown as Tree,
  "automation": m_fr_automation as unknown as Tree,
  "billing": m_fr_billing as unknown as Tree,
  "byok": m_fr_byok as unknown as Tree,
  "clients": m_fr_clients as unknown as Tree,
  "common": m_fr_common as unknown as Tree,
  "contracts": m_fr_contracts as unknown as Tree,
  "dashboard": m_fr_dashboard as unknown as Tree,
  "disclaimer": m_fr_disclaimer as unknown as Tree,
  "documents": m_fr_documents as unknown as Tree,
  "governance": m_fr_governance as unknown as Tree,
  "hitl": m_fr_hitl as unknown as Tree,
  "legal": m_fr_legal as unknown as Tree,
  "matters": m_fr_matters as unknown as Tree,
  "nav": m_fr_nav as unknown as Tree,
  "notifications": m_fr_notifications as unknown as Tree,
  "settings": m_fr_settings as unknown as Tree,
  "sidebar": m_fr_sidebar as unknown as Tree,
  "topbar": m_fr_topbar as unknown as Tree,
  "users": m_fr_users as unknown as Tree,
};

const ES: Record<string, Tree> = {
  "analysis": m_es_analysis as unknown as Tree,
  "auth": m_es_auth as unknown as Tree,
  "automation": m_es_automation as unknown as Tree,
  "billing": m_es_billing as unknown as Tree,
  "byok": m_es_byok as unknown as Tree,
  "clients": m_es_clients as unknown as Tree,
  "common": m_es_common as unknown as Tree,
  "contracts": m_es_contracts as unknown as Tree,
  "dashboard": m_es_dashboard as unknown as Tree,
  "disclaimer": m_es_disclaimer as unknown as Tree,
  "documents": m_es_documents as unknown as Tree,
  "governance": m_es_governance as unknown as Tree,
  "hitl": m_es_hitl as unknown as Tree,
  "legal": m_es_legal as unknown as Tree,
  "matters": m_es_matters as unknown as Tree,
  "nav": m_es_nav as unknown as Tree,
  "notifications": m_es_notifications as unknown as Tree,
  "settings": m_es_settings as unknown as Tree,
  "sidebar": m_es_sidebar as unknown as Tree,
  "topbar": m_es_topbar as unknown as Tree,
  "users": m_es_users as unknown as Tree,
};

const BUNDLES_RAW: Record<Locale, Record<string, Tree>> = {
  "en": EN,
  "ms": MS,
  "id": ID,
  "th": TH,
  "vi": VI,
  "tl": TL,
  "km": KM,
  "lo": LO,
  "my": MY,
  "bn": BN,
  "jv": JV,
  "zh-CN": ZH_CN,
  "zh-TW": ZH_TW,
  "ar": AR,
  "ja": JA,
  "ko": KO,
  "fr": FR,
  "es": ES,
};

function buildBundle(locale: Locale): Record<string, unknown> {
  const source = BUNDLES_RAW[locale] ?? BUNDLES_RAW[DEFAULT_LOCALE];
  const en = BUNDLES_RAW[DEFAULT_LOCALE];
  const bundle: Record<string, unknown> = {};
  for (const ns of Object.keys(en)) {
    bundle[ns] = locale === DEFAULT_LOCALE ? (en[ns] ?? {}) : deepMerge(en[ns] ?? {}, source[ns]);
  }
  for (const ns of Object.keys(source)) {
    if (!(ns in bundle)) bundle[ns] = source[ns];
  }
  return bundle;
}

export const BUNDLES: Record<Locale, Record<string, unknown>> = Object.fromEntries(
  (Object.keys(BUNDLES_RAW) as Locale[]).map((l) => [l, buildBundle(l)])
) as Record<Locale, Record<string, unknown>>;

export function loadMessages(locale: Locale): Record<string, unknown> {
  return BUNDLES[locale] ?? BUNDLES[DEFAULT_LOCALE];
}

export function getFallbackMessages(): Record<string, unknown> {
  return BUNDLES[DEFAULT_LOCALE];
}

export function availableLocales(): Locale[] {
  return Object.keys(BUNDLES) as Locale[];
}

export const NAMESPACES = ["analysis", "auth", "automation", "billing", "byok", "clients", "common", "contracts", "dashboard", "disclaimer", "documents", "governance", "hitl", "legal", "matters", "nav", "notifications", "settings", "sidebar", "topbar", "users"] as const;
export type Namespace = (typeof NAMESPACES)[number];
