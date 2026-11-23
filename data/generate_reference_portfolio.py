"""Deterministic generator for the FICTIONAL 30-application reference portfolio
(ParentCo 'Aurelia Group' carving out 'Nova Components'). No randomness.
Real carve-out portfolios are confidential, so this portfolio is fictional by design;
the engine is separately validated on a real dependency graph (benchmarks/real_pypi_graph.py).
Run: python data/generate_reference_portfolio.py"""
import csv, pathlib
OUT = pathlib.Path(__file__).parent / "portfolio"
# app_id, name, domain, scope, criticality, hosting, eol_year
APPS = [
("A01","SAP S/4HANA ERP","Finance & Supply","shared",5,"I04",""),
("A02","Salesforce CRM","Sales","carve",4,"I02",""),
("A03","Workday HCM","HR","shared",5,"I02",""),
("A04","Payroll Engine","HR","carve",5,"I01",""),
("A05","Enterprise Data Warehouse","Analytics","shared",4,"I02",""),
("A06","BI Reporting","Analytics","carve",3,"I02",""),
("A07","MES Plant Floor","Manufacturing","carve",5,"I03","2028"),
("A08","PLM","Engineering","carve",4,"I01",""),
("A09","Warehouse Management","Logistics","carve",4,"I01",""),
("A10","Transport Management","Logistics","carve",3,"I02",""),
("A11","E-commerce Portal","Sales","carve",4,"I02",""),
("A12","Customer Portal","Sales","carve",3,"I02",""),
("A13","Pricing Engine","Sales","carve",4,"I01","2027"),
("A14","CPQ","Sales","carve",3,"I02",""),
("A15","Treasury Management","Finance","retain",5,"I08",""),
("A16","Group Consolidation","Finance","retain",5,"I01",""),
("A17","Procurement (Ariba)","Procurement","shared",4,"I02",""),
("A18","AP Automation","Finance","carve",3,"I01",""),
("A19","Identity Provider / AD","IT","shared",5,"I01",""),
("A20","Email & Collaboration","IT","shared",5,"I02",""),
("A21","ITSM (ServiceNow)","IT","shared",3,"I02",""),
("A22","Group Intranet","IT","retain",1,"I07",""),
("A23","Quality Management","Quality","carve",4,"I01",""),
("A24","EHS Safety","Quality","carve",3,"I02",""),
("A25","Master Data Management","Data","shared",4,"I01",""),
("A26","Integration Bus (ESB)","IT","shared",5,"I01",""),
("A27","Document Management","IT","carve",3,"I01",""),
("A28","Contract Management","Legal","carve",2,"I02",""),
("A29","Legacy Order Management","Sales","carve",3,"I01","2027"),
("A30","Legacy Billing","Finance","carve",3,"I01","2027"),
]
# infra_id, name, type, scope, depends_on
INFRA = [
("I01","DC Frankfurt VMware Cluster","compute","shared","I05"),
("I02","Azure Landing Zone","cloud","shared","I05"),
("I03","Plant OT Network","network","carve",""),
("I04","HANA Appliance","compute","shared","I05"),
("I05","WAN / SD-WAN","network","shared",""),
("I06","Backup & DR Platform","storage","shared","I01"),
("I07","Citrix VDI Farm","compute","retain","I01"),
("I08","SWIFT Bank Connectivity","network","retain",""),
]
IFACES = []   # (provider, consumer, protocol); the consumer depends on the provider
def prov(p, consumers, proto):
    for c in consumers.split():
        IFACES.append((p, c, proto))
prov("A19","A20 A21 A03 A02 A11 A12 A27 A17 A24 A26 A22","SAML/LDAP")
prov("A26","A01 A02 A07 A09 A11 A17 A18 A25","REST/MQ")
prov("A25","A01 A02 A08 A09 A13 A07 A29","MDM-sync")
prov("A01","A25 A09 A18 A04 A06 A29 A17 A10 A30 A05 A16 A15 A13","IDoc/RFC")
prov("A03","A04 A05 A21 A24","API")
prov("A05","A06","SQL")
prov("A09","A10 A05 A11","API")
prov("A08","A07 A23","STEP/API")
prov("A07","A05 A23","OPC-UA/DB")
prov("A27","A28 A23 A08","CMIS")
prov("A17","A18 A28","cXML")
prov("A02","A14 A05 A12","API")
prov("A13","A14 A11","API")
prov("A14","A13","API")
prov("A29","A12 A30","API")
prov("A30","A29","batch")
prov("A15","A18 A04","SWIFT-file")
prov("A16","A06","batch")
DS = [  # ds_id, name, owner, hosted_on, users, classification
("D01","ERP Database","A01","I04","A01;A05","financial"),
("D02","CRM Data","A02","I02","A02;A14","personal"),
("D03","DWH Store","A05","I02","A05;A06","internal"),
("D04","MES Historian","A07","I03","A07;A23","internal"),
("D05","PLM Vault","A08","I01","A08;A23","ip"),
("D06","HR Master Data","A03","I02","A03;A04;A24","personal"),
("D07","MDM Hub DB","A25","I01","A25;A13","internal"),
("D08","Document Repository","A27","I01","A27;A28;A23","confidential"),
("D09","Order Database","A29","I01","A29;A30;A12","personal"),
("D10","Customer Master","A25","I01","A02;A11;A12;A29","personal"),
]
CONTRACTS = [  # id, vendor, covers, assignable, change_of_control, annual_cost_keur, notice_months
("K01","SAP SE","A01;A25","consent","yes",2400,6),
("K02","Salesforce","A02;A14","consent","no",650,3),
("K03","Workday","A03;A04","consent","yes",900,6),
("K04","Microsoft EA","A19;A20","no","yes",1800,12),
("K05","ServiceNow","A21","yes","no",300,3),
("K06","Siemens Opcenter","A07","consent","no",700,6),
("K07","Dassault Systemes","A08","no","yes",520,9),
("K08","Manhattan Associates","A09","yes","no",410,6),
("K09","SAP Ariba","A17;A18","consent","yes",380,3),
("K10","Oracle","A13","no","yes",290,12),
("K11","Veeva","A23","yes","no",240,3),
("K12","MuleSoft","A26","consent","yes",560,6),
("K13","OpenText","A27;A28","yes","no",210,3),
("K14","Deutsche Telekom","I05","consent","no",1100,12),
]
TSA = [  # tsa_id, name, supports, monthly_cost_keur, term_months
("T01","ERP hosting & support","A01;A25;A09;A10;A18",120,18),
("T02","Identity, M365 & document services","A19;A20;A21;A27;A28",60,12),
("T03","Payroll processing","A04;A03",45,9),
("T04","Integration platform operations","A26",35,12),
("T05","Treasury & bank connectivity","A18;A04",25,12),
("T06","Group reporting feed","A06;A05",15,6),
("T07","Data centre hosting & network","I01;I05;A29;A30;A08;A23",90,12),
("T08","Legacy order & billing run","A29;A30",30,6),
]
def w(name, header, rows):
    with open(OUT / f"{name}.csv", "w", newline="", encoding="utf-8") as f:
        c = csv.writer(f); c.writerow(header); c.writerows(rows)
def write_all():
    OUT.mkdir(parents=True, exist_ok=True)
    w("applications",["app_id","name","domain","scope","criticality","hosting","eol_year"],APPS)
    w("interfaces",["interface_id","provider","consumer","protocol"],
      [(f"IF{i+1:03d}",p,c,pr) for i,(p,c,pr) in enumerate(IFACES)])
    w("datastores",["ds_id","name","owner","hosted_on","users","classification"],DS)
    w("infrastructure",["infra_id","name","type","scope","depends_on"],INFRA)
    w("contracts",["contract_id","vendor","covers","assignable","change_of_control","annual_cost_keur","notice_months"],CONTRACTS)
    w("tsa_services",["tsa_id","name","supports","monthly_cost_keur","term_months"],TSA)
if __name__ == "__main__":
    write_all(); print("apps",len(APPS),"interfaces",len(IFACES))
