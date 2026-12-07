"""Canonical schema and multilingual header/enum lexicon (EN/DE/FR/ES). Other languages are handled by cognate and
content-based matching; enum labels that cannot be resolved are surfaced for confirmation."""
TABLES = {
 "applications":   ["app_id","name","domain","scope","criticality","hosting","eol_year","depends_on"],
 "interfaces":     ["interface_id","provider","consumer","protocol"],
 "datastores":     ["ds_id","name","owner","hosted_on","users","classification"],
 "infrastructure": ["infra_id","name","type","scope","depends_on"],
 "contracts":      ["contract_id","vendor","covers","assignable","change_of_control","annual_cost_keur","notice_months"],
 "tsa_services":   ["tsa_id","name","supports","monthly_cost_keur","term_months"],
}
REQUIRED = {"applications":{"app_id","name","scope"},"interfaces":set(),"datastores":{"ds_id"},
            "infrastructure":{"infra_id"},"contracts":{"contract_id","covers"},"tsa_services":{"tsa_id","supports"}}
# value kind of every canonical column: drives content-based matching
KIND = {"app_id":"id_app","ds_id":"id_ds","infra_id":"id_infra","interface_id":"id","contract_id":"id","tsa_id":"id",
 "provider":"ref_app","consumer":"ref_app","owner":"ref_app","hosting":"ref_infra","hosted_on":"ref_infra",
 "users":"list_app","covers":"list_any","supports":"list_any","depends_on":"list_any",
 "scope":"enum","assignable":"enum","change_of_control":"enum","classification":"text",
 "criticality":"int","eol_year":"int","notice_months":"int","term_months":"int",
 "annual_cost_keur":"num","monthly_cost_keur":"num",
 "name":"text","domain":"text","protocol":"text","vendor":"text","type":"text"}
# header phrases, '|' separated; each phrase is compared token-wise
_L = {
 "app_id":"app id|application id|app code|app key|id|anwendung id|anwendungs id|anwendungskennung|applikation id|id application|id aplicacion|identifiant application",
 "name":"name|title|label|bezeichnung|benennung|nom|libelle|nombre|titulo|designation",
 "domain":"domain|business domain|capability|area|function|domaene|bereich|fachbereich|domaine metier|domaine|dominio|funktion|fonction",
 "scope":"scope|perimeter|disposition|carve status|separation scope|umfang|geltungsbereich|zuordnung|perimetre|alcance|ambito",
 "criticality":"criticality|business criticality|priority|tier|kritikalitaet|kritikalitat|kritikalit|geschaeftskritikalitaet|criticite|criticidad",
 "hosting":"hosting|hosting platform|hosted on|platform|runs on|hosting plattform|plattform|betrieben auf|hebergement|plateforme|alojamiento|plataforma",
 "eol_year":"eol year|end of life year|end of life|eol|support end year|eol jahr|ende lebenszyklus|annee fin de vie|fin de vie|anio fin vida|fin de vida",
 "depends_on":"depends on|dependencies|requires|abhaengig von|abhangig von|abhaengigkeiten|depend de|dependances|depende de|dependencias",
 "interface_id":"interface id|interface|link id|schnittstellen id|schnittstelle|id interface|id interfaz|interfaz",
 "provider":"provider|source|from|producer|supplier system|upstream|quelle|von|anbieter|lieferant system|emetteur|fournisseur|origine systeme|origen|proveedor|emisor",
 "consumer":"consumer|target|to|destination|downstream|ziel|nach|verbraucher|empfaenger|destinataire|consommateur|cible|destino|consumidor|receptor",
 "protocol":"protocol|technology|type of interface|protokoll|schnittstellentyp|protocole|protocolo",
 "ds_id":"datastore id|data store id|database id|db id|datenspeicher id|datenbank id|id datastore|id base donnees|id almacen datos|id base datos",
 "owner":"owner|owner app|owning application|eigentuemer|eigentumer|eigentuemer anwendung|besitzer|proprietaire|application proprietaire|propietario|aplicacion propietaria",
 "hosted_on":"hosted on|runs on|host|infrastructure|gehostet auf|laeuft auf|heberge sur|heberge|alojado en|aloja en",
 "users":"users|used by|consumers apps|user applications|nutzer|nutzer anwendungen|verwendet von|utilisateurs|applications utilisatrices|utilise par|usuarios|aplicaciones usuarias|usado por",
 "classification":"classification|data class|sensitivity|datenklasse|klassifizierung|schutzbedarf|classification donnees|sensibilite|clasificacion|clasificacion datos",
 "infra_id":"infra id|infrastructure id|asset id|infrastruktur id|id infrastructure|id infraestructura",
 "type":"type|kind|category|typ|art|kategorie|categorie|tipo|clase",
 "contract_id":"contract id|agreement id|vertrags id|vertrag id|id contrat|id contrato",
 "vendor":"vendor|supplier|counterparty|licensor|lieferant|anbieter firma|vertragspartner|fournisseur|contrepartie|proveedor|contraparte",
 "covers":"covers|covered assets|applies to|scope assets|gilt fuer|deckt|abgedeckte anwendungen|couvre|concerne|cubre|aplica a",
 "assignable":"assignable|transferable|assignment|assignability|uebertragbar|abtretbar|abtretung|cessible|cession|cesible|transferible",
 "change_of_control":"change of control|coc|change of control clause|kontrollwechsel|kontrollwechselklausel|changement de controle|cambio de control|cambio de control clausula",
 "annual_cost_keur":"annual cost keur|annual cost|yearly cost|cost per year|jahreskosten keur|jahreskosten|kosten pro jahr|cout annuel keur|cout annuel|coste anual keur|coste anual",
 "notice_months":"notice months|notice period months|notice period|kuendigungsfrist monate|kuendigungsfrist|preavis mois|preavis|preaviso meses|preaviso",
 "tsa_id":"tsa id|service id|tsa service id|tsa nr|id tsa|id servicio",
 "supports":"supports|supported assets|covers assets|supported applications|unterstuetzt|unterstutzt|unterstuetzte anwendungen|soutient|applications soutenues|apoya|aplicaciones apoyadas|servicios apoyados",
 "monthly_cost_keur":"monthly cost keur|monthly cost|monthly fee|cost per month|monatskosten keur|monatskosten|monatliche kosten|cout mensuel keur|cout mensuel|coste mensual keur|coste mensual",
 "term_months":"term months|term|duration months|duration|tsa term|laufzeit monate|laufzeit|dauer|duree mois|duree|duracion meses|duracion",
}
LEXICON = {k:[p.strip() for p in v.split("|")] for k,v in _L.items()}
# enum lexica (normalised: lowercase, accents stripped)
ENUM = {
 "scope": {"carve":"carve carve-out carveout newco transfer transferred divest divested in scope uebernehmen uebergang verkauf transferer transferir",
           "retain":"retain retained parent parentco remainco keep stay behalten verbleibt conserver conservar retener",
           "shared":"shared split both gemeinsam geteilt partage partagee mutualise compartido"},
 "assignable": {"yes":"yes y true 1 ja oui si x freely free",
                "no":"no n false 0 nein non not assignable",
                "consent":"consent consent required consent needed conditional zustimmung zustimmung erforderlich accord accord requis consentimiento consentimiento requerido"},
 "change_of_control": {"yes":"yes y true 1 ja oui si x","no":"no n false 0 nein non"},
}
ENUM_TARGET = {"scope":"scope","assignable":"assignable","change_of_control":"change_of_control"}
