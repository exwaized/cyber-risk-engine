// ============================================================
// Neo4j Seed Data — AI Cyber Risk Propagation Engine
// Run: cypher-shell -u neo4j -p password123 < neo4j_seed.cypher
// ============================================================

// ── Vendors ─────────────────────────────────────────────────
MERGE (:Vendor {id:"vendor_acme",    name:"ACME Cloud Solutions",   tier:1, country:"US", criticality_score:9.2})
MERGE (:Vendor {id:"vendor_sigma",   name:"Sigma Data Systems",     tier:2, country:"IN", criticality_score:7.8})
MERGE (:Vendor {id:"vendor_bolt",    name:"Bolt Payment Gateway",   tier:1, country:"US", criticality_score:9.5})
MERGE (:Vendor {id:"vendor_nexus",   name:"Nexus Identity Provider",tier:2, country:"UK", criticality_score:8.1})
MERGE (:Vendor {id:"vendor_terra",   name:"Terra Infrastructure",   tier:3, country:"DE", criticality_score:6.4})
MERGE (:Vendor {id:"vendor_crest",   name:"Crest Analytics",        tier:2, country:"US", criticality_score:7.2})
MERGE (:Vendor {id:"vendor_alpine",  name:"Alpine Security Tools",  tier:3, country:"CH", criticality_score:5.8})
MERGE (:Vendor {id:"vendor_prism",   name:"Prism Backup Services",  tier:3, country:"CA", criticality_score:6.9})
MERGE (:Vendor {id:"vendor_orbit",   name:"Orbit Communications",   tier:2, country:"US", criticality_score:7.6})
MERGE (:Vendor {id:"vendor_vertex",  name:"Vertex AI Platform",     tier:1, country:"US", criticality_score:8.7});

// ── Applications ────────────────────────────────────────────
MERGE (:Application {id:"app_erp",       name:"ERP Core System",         type:"ERP",      hosting:"on-prem",  owner_bu:"bu_finance"})
MERGE (:Application {id:"app_crm",       name:"CRM Platform",            type:"CRM",      hosting:"cloud",    owner_bu:"bu_sales"})
MERGE (:Application {id:"app_payments",  name:"Payment Processing App",  type:"fintech",  hosting:"cloud",    owner_bu:"bu_finance"})
MERGE (:Application {id:"app_iam",       name:"Identity & Access Mgmt",  type:"security", hosting:"hybrid",   owner_bu:"bu_it"})
MERGE (:Application {id:"app_analytics", name:"Business Analytics",      type:"analytics",hosting:"cloud",    owner_bu:"bu_ops"})
MERGE (:Application {id:"app_backup",    name:"Backup & DR System",      type:"infra",    hosting:"cloud",    owner_bu:"bu_it"})
MERGE (:Application {id:"app_comms",     name:"Internal Communications", type:"collab",   hosting:"cloud",    owner_bu:"bu_hr"})
MERGE (:Application {id:"app_supply",    name:"Supply Chain Portal",     type:"scm",      hosting:"on-prem",  owner_bu:"bu_ops"})
MERGE (:Application {id:"app_ml",        name:"ML Model Serving",        type:"ai",       hosting:"cloud",    owner_bu:"bu_tech"})
MERGE (:Application {id:"app_hr",        name:"HR Information System",   type:"hris",     hosting:"cloud",    owner_bu:"bu_hr"});

// ── Business Units ───────────────────────────────────────────
MERGE (:BusinessUnit {id:"bu_finance", name:"Finance",        revenue_impact_per_hour:150000})
MERGE (:BusinessUnit {id:"bu_sales",   name:"Sales",          revenue_impact_per_hour:80000})
MERGE (:BusinessUnit {id:"bu_ops",     name:"Operations",     revenue_impact_per_hour:120000})
MERGE (:BusinessUnit {id:"bu_it",      name:"IT",             revenue_impact_per_hour:50000})
MERGE (:BusinessUnit {id:"bu_hr",      name:"HR",             revenue_impact_per_hour:30000})
MERGE (:BusinessUnit {id:"bu_tech",    name:"Technology",     revenue_impact_per_hour:90000});

// ── Databases ────────────────────────────────────────────────
MERGE (:Database {id:"db_customer", name:"Customer PII Database",  classification:"confidential", contains_pii:true})
MERGE (:Database {id:"db_financial",name:"Financial Records DB",   classification:"restricted",   contains_pii:false})
MERGE (:Database {id:"db_ops",      name:"Operations DB",          classification:"internal",     contains_pii:false})
MERGE (:Database {id:"db_hr",       name:"HR & Payroll Database",  classification:"restricted",   contains_pii:true});

// ── Cloud Services ───────────────────────────────────────────
MERGE (:CloudService {id:"cs_aws_prod",  name:"AWS Production",   provider:"AWS",   region:"us-east-1"})
MERGE (:CloudService {id:"cs_azure_dr",  name:"Azure DR Site",    provider:"Azure", region:"eastus"})
MERGE (:CloudService {id:"cs_gcp_ml",    name:"GCP ML Platform",  provider:"GCP",   region:"us-central1"});

// ── Insurance Policies ───────────────────────────────────────
MERGE (:InsurancePolicy {id:"pol_cyber1",   carrier:"AIG",         coverage_type:"cyber_liability",     limit:10000000, deductible:250000,  exclusions:["war","intentional acts","unpatched systems"]})
MERGE (:InsurancePolicy {id:"pol_cyber2",   carrier:"Chubb",       coverage_type:"ransomware_response", limit:5000000,  deductible:100000,  exclusions:["cryptocurrency payments","nation state"]})
MERGE (:InsurancePolicy {id:"pol_errors",   carrier:"Beazley",     coverage_type:"errors_omissions",    limit:3000000,  deductible:50000,   exclusions:["fraud","bodily injury"]});

// ── Regulatory Entities ──────────────────────────────────────
MERGE (:RegulatoryEntity {id:"reg_gdpr",  name:"GDPR",  jurisdiction:"EU", penalty_range:"up to 4% of global revenue"})
MERGE (:RegulatoryEntity {id:"reg_pci",   name:"PCI-DSS",jurisdiction:"Global",penalty_range:"$5k-$100k/month"})
MERGE (:RegulatoryEntity {id:"reg_sec",   name:"SEC",   jurisdiction:"US", penalty_range:"variable civil penalty"});

// ── Relationships ────────────────────────────────────────────

// Vendor → Application (SUPPLIES)
MATCH (v:Vendor {id:"vendor_acme"}),   (a:Application {id:"app_erp"})      MERGE (v)-[:SUPPLIES]->(a);
MATCH (v:Vendor {id:"vendor_bolt"}),   (a:Application {id:"app_payments"}) MERGE (v)-[:SUPPLIES]->(a);
MATCH (v:Vendor {id:"vendor_nexus"}),  (a:Application {id:"app_iam"})      MERGE (v)-[:SUPPLIES]->(a);
MATCH (v:Vendor {id:"vendor_sigma"}),  (a:Application {id:"app_analytics"})MERGE (v)-[:SUPPLIES]->(a);
MATCH (v:Vendor {id:"vendor_prism"}),  (a:Application {id:"app_backup"})   MERGE (v)-[:SUPPLIES]->(a);
MATCH (v:Vendor {id:"vendor_orbit"}),  (a:Application {id:"app_comms"})    MERGE (v)-[:SUPPLIES]->(a);
MATCH (v:Vendor {id:"vendor_vertex"}), (a:Application {id:"app_ml"})       MERGE (v)-[:SUPPLIES]->(a);
MATCH (v:Vendor {id:"vendor_crest"}),  (a:Application {id:"app_supply"})   MERGE (v)-[:SUPPLIES]->(a);
MATCH (v:Vendor {id:"vendor_terra"}),  (a:Application {id:"app_hr"})       MERGE (v)-[:SUPPLIES]->(a);
MATCH (v:Vendor {id:"vendor_alpine"}), (a:Application {id:"app_crm"})      MERGE (v)-[:SUPPLIES]->(a);

// App → App (DEPENDS_ON)
MATCH (a:Application {id:"app_payments"}), (b:Application {id:"app_iam"})  MERGE (a)-[:DEPENDS_ON]->(b);
MATCH (a:Application {id:"app_crm"}),      (b:Application {id:"app_iam"})  MERGE (a)-[:DEPENDS_ON]->(b);
MATCH (a:Application {id:"app_erp"}),      (b:Application {id:"app_payments"}) MERGE (a)-[:DEPENDS_ON]->(b);
MATCH (a:Application {id:"app_analytics"}),(b:Application {id:"app_erp"})  MERGE (a)-[:DEPENDS_ON]->(b);
MATCH (a:Application {id:"app_supply"}),   (b:Application {id:"app_erp"})  MERGE (a)-[:DEPENDS_ON]->(b);
MATCH (a:Application {id:"app_ml"}),       (b:Application {id:"app_analytics"}) MERGE (a)-[:DEPENDS_ON]->(b);
MATCH (a:Application {id:"app_backup"}),   (b:Application {id:"app_erp"})  MERGE (a)-[:DEPENDS_ON]->(b);

// App → CloudService (HOSTED_ON)
MATCH (a:Application {id:"app_erp"}),      (c:CloudService {id:"cs_aws_prod"}) MERGE (a)-[:HOSTED_ON]->(c);
MATCH (a:Application {id:"app_payments"}), (c:CloudService {id:"cs_aws_prod"}) MERGE (a)-[:HOSTED_ON]->(c);
MATCH (a:Application {id:"app_ml"}),       (c:CloudService {id:"cs_gcp_ml"})  MERGE (a)-[:HOSTED_ON]->(c);
MATCH (a:Application {id:"app_backup"}),   (c:CloudService {id:"cs_azure_dr"}) MERGE (a)-[:HOSTED_ON]->(c);

// App → Database (ACCESSES)
MATCH (a:Application {id:"app_erp"}),      (d:Database {id:"db_financial"})  MERGE (a)-[:ACCESSES]->(d);
MATCH (a:Application {id:"app_crm"}),      (d:Database {id:"db_customer"})   MERGE (a)-[:ACCESSES]->(d);
MATCH (a:Application {id:"app_hr"}),       (d:Database {id:"db_hr"})         MERGE (a)-[:ACCESSES]->(d);
MATCH (a:Application {id:"app_analytics"}),(d:Database {id:"db_ops"})        MERGE (a)-[:ACCESSES]->(d);
MATCH (a:Application {id:"app_payments"}), (d:Database {id:"db_financial"})  MERGE (a)-[:ACCESSES]->(d);

// BusinessUnit → Application (CRITICAL_FOR)
MATCH (b:BusinessUnit {id:"bu_finance"}),(a:Application {id:"app_erp"})      MERGE (b)-[:CRITICAL_FOR]->(a);
MATCH (b:BusinessUnit {id:"bu_finance"}),(a:Application {id:"app_payments"}) MERGE (b)-[:CRITICAL_FOR]->(a);
MATCH (b:BusinessUnit {id:"bu_sales"}),  (a:Application {id:"app_crm"})      MERGE (b)-[:CRITICAL_FOR]->(a);
MATCH (b:BusinessUnit {id:"bu_ops"}),    (a:Application {id:"app_supply"})   MERGE (b)-[:CRITICAL_FOR]->(a);
MATCH (b:BusinessUnit {id:"bu_tech"}),   (a:Application {id:"app_ml"})       MERGE (b)-[:CRITICAL_FOR]->(a);

// Vendor → InsurancePolicy (INSURED_BY)
MATCH (v:Vendor {id:"vendor_acme"}), (p:InsurancePolicy {id:"pol_cyber1"}) MERGE (v)-[:INSURED_BY]->(p);
MATCH (v:Vendor {id:"vendor_bolt"}), (p:InsurancePolicy {id:"pol_cyber2"}) MERGE (v)-[:INSURED_BY]->(p);
MATCH (v:Vendor {id:"vendor_bolt"}), (p:InsurancePolicy {id:"pol_errors"}) MERGE (v)-[:INSURED_BY]->(p);
MATCH (v:Vendor {id:"vendor_nexus"}),(p:InsurancePolicy {id:"pol_cyber1"}) MERGE (v)-[:INSURED_BY]->(p);

// Vendor → RegulatoryEntity (SUBJECT_TO)
MATCH (v:Vendor {id:"vendor_acme"}), (r:RegulatoryEntity {id:"reg_gdpr"}) MERGE (v)-[:SUBJECT_TO]->(r);
MATCH (v:Vendor {id:"vendor_bolt"}), (r:RegulatoryEntity {id:"reg_pci"})  MERGE (v)-[:SUBJECT_TO]->(r);
MATCH (v:Vendor {id:"vendor_bolt"}), (r:RegulatoryEntity {id:"reg_sec"})  MERGE (v)-[:SUBJECT_TO]->(r);
MATCH (v:Vendor {id:"vendor_sigma"}),(r:RegulatoryEntity {id:"reg_gdpr"}) MERGE (v)-[:SUBJECT_TO]->(r);
