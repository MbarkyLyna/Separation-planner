"""Generate re-skinned copies of the canonical portfolio (other language, delimiter, decimal format, column/row order, layout)
with exact ground truth. DE/FR/ES are covered by the lexicon (dev set); IT/NL and the adjacency layout are HELD OUT.
Limitation: content is identical to the canonical portfolio, so this tests ingestion robustness, not model generalisation to new businesses."""
import csv, pathlib, random, shutil
def _rows(path):
    with open(path, encoding="utf-8", newline="") as f: return list(csv.DictReader(f))

H = {  # canonical column -> header per language
"en": {},
"de": dict(app_id="anwendungs_id",name="bezeichnung",domain="fachbereich",scope="umfang",criticality="kritikalitaet",hosting="hosting_plattform",eol_year="eol_jahr",depends_on="abhaengig_von",interface_id="schnittstellen_id",provider="quelle",consumer="ziel",protocol="protokoll",ds_id="datenspeicher_id",owner="eigentuemer_anwendung",hosted_on="gehostet_auf",users="nutzer_anwendungen",classification="datenklasse",infra_id="infrastruktur_id",type="typ",contract_id="vertrags_id",vendor="lieferant",covers="gilt_fuer",assignable="uebertragbar",change_of_control="kontrollwechsel",annual_cost_keur="jahreskosten_keur",notice_months="kuendigungsfrist_monate",tsa_id="tsa_id",supports="unterstuetzt",monthly_cost_keur="monatskosten_keur",term_months="laufzeit_monate"),
"fr": dict(app_id="id_application",name="libelle",domain="domaine_metier",scope="perimetre",criticality="criticite",hosting="hebergement",eol_year="annee_fin_de_vie",depends_on="depend_de",interface_id="id_interface",provider="emetteur",consumer="destinataire",protocol="protocole",ds_id="id_base_donnees",owner="application_proprietaire",hosted_on="heberge_sur",users="applications_utilisatrices",classification="classification_donnees",infra_id="id_infrastructure",type="type",contract_id="id_contrat",vendor="fournisseur",covers="couvre",assignable="cessible",change_of_control="changement_de_controle",annual_cost_keur="cout_annuel_keur",notice_months="preavis_mois",tsa_id="id_tsa",supports="services_supportes",monthly_cost_keur="cout_mensuel_keur",term_months="duree_mois"),
"es": dict(app_id="id_aplicacion",name="nombre",domain="dominio_negocio",scope="alcance",criticality="criticidad",hosting="alojamiento",eol_year="anio_fin_vida",depends_on="depende_de",interface_id="id_interfaz",provider="origen",consumer="destino",protocol="protocolo",ds_id="id_almacen_datos",owner="aplicacion_propietaria",hosted_on="alojado_en",users="aplicaciones_usuarias",classification="clasificacion_datos",infra_id="id_infraestructura",type="tipo",contract_id="id_contrato",vendor="proveedor",covers="cubre",assignable="cesible",change_of_control="cambio_de_control",annual_cost_keur="coste_anual_keur",notice_months="preaviso_meses",tsa_id="id_tsa",supports="servicios_soportados",monthly_cost_keur="coste_mensual_keur",term_months="duracion_meses"),
"it": dict(app_id="id_applicazione",name="denominazione",domain="dominio_aziendale",scope="perimetro",criticality="criticita",hosting="hosting",eol_year="anno_fine_vita",depends_on="dipende_da",interface_id="id_interfaccia",provider="origine",consumer="destinazione",protocol="protocollo",ds_id="id_archivio_dati",owner="applicazione_proprietaria",hosted_on="ospitato_su",users="applicazioni_utilizzatrici",classification="classificazione_dati",infra_id="id_infrastruttura",type="tipo",contract_id="id_contratto",vendor="fornitore",covers="copre",assignable="cedibile",change_of_control="cambio_di_controllo",annual_cost_keur="costo_annuo_keur",notice_months="preavviso_mesi",tsa_id="id_tsa",supports="servizi_supportati",monthly_cost_keur="costo_mensile_keur",term_months="durata_mesi"),
"pt": dict(app_id="id_aplicacao",name="designacao",domain="dominio_negocio",scope="ambito",criticality="criticidade",hosting="alojamento",eol_year="ano_fim_de_vida",depends_on="depende_de",interface_id="id_interface",provider="origem",consumer="destino",protocol="protocolo",ds_id="id_base_dados",owner="aplicacao_proprietaria",hosted_on="alojado_em",users="aplicacoes_utilizadoras",classification="classificacao_dados",infra_id="id_infraestrutura",type="tipo",contract_id="id_contrato",vendor="fornecedor",covers="abrange",assignable="cedivel",change_of_control="mudanca_de_controlo",annual_cost_keur="custo_anual_keur",notice_months="pre_aviso_meses",tsa_id="id_tsa",supports="servicos_suportados",monthly_cost_keur="custo_mensal_keur",term_months="duracao_meses"),
"sv": dict(app_id="applikations_id",name="benamning",domain="affarsomrade",scope="omfattning",criticality="kritikalitet",hosting="driftplattform",eol_year="slut_pa_livscykel_ar",depends_on="beroende_av",interface_id="granssnitt_id",provider="kalla",consumer="mal",protocol="protokoll",ds_id="datalager_id",owner="agande_applikation",hosted_on="driftas_pa",users="anvandande_applikationer",classification="dataklassificering",infra_id="infrastruktur_id",type="typ",contract_id="avtals_id",vendor="leverantor",covers="omfattar",assignable="overlatbar",change_of_control="kontrollbyte",annual_cost_keur="arskostnad_keur",notice_months="uppsagningstid_manader",tsa_id="tsa_id",supports="stodda_tjanster",monthly_cost_keur="manadskostnad_keur",term_months="loptid_manader"),
"nl": dict(app_id="applicatie_id",name="naam",domain="bedrijfsdomein",scope="reikwijdte",criticality="kritikaliteit",hosting="hostingplatform",eol_year="einde_levensduur_jaar",depends_on="afhankelijk_van",interface_id="interface_id",provider="bron",consumer="doel",protocol="protocol",ds_id="datastore_id",owner="eigenaar_applicatie",hosted_on="gehost_op",users="gebruikende_applicaties",classification="dataclassificatie",infra_id="infrastructuur_id",type="type",contract_id="contract_id",vendor="leverancier",covers="dekt",assignable="overdraagbaar",change_of_control="wijziging_zeggenschap",annual_cost_keur="jaarkosten_keur",notice_months="opzegtermijn_maanden",tsa_id="tsa_id",supports="ondersteunde_diensten",monthly_cost_keur="maandkosten_keur",term_months="looptijd_maanden"),
}
E = {  # enum value translations
"en": {},
"de": {"carve":"uebernehmen","retain":"behalten","shared":"geteilt","consent":"zustimmung_erforderlich","yes":"ja","no":"nein"},
"fr": {"carve":"transferer","retain":"conserver","shared":"partage","consent":"accord_requis","yes":"oui","no":"non"},
"es": {"carve":"transferir","retain":"retener","shared":"compartido","consent":"consentimiento_requerido","yes":"si","no":"no"},
"it": {"carve":"trasferire","retain":"mantenere","shared":"condiviso","consent":"consenso_richiesto","yes":"si","no":"no"},
"pt": {"carve":"transferir","retain":"manter","shared":"partilhado","consent":"consentimento_necessario","yes":"sim","no":"nao"},
"sv": {"carve":"overfora","retain":"behalla","shared":"delad","consent":"samtycke_kravs","yes":"ja","no":"nej"},
"nl": {"carve":"overdragen","retain":"behouden","shared":"gedeeld","consent":"toestemming_vereist","yes":"ja","no":"nee"},
}
FILES = {
"en": {}, "de": dict(applications="anwendungen",interfaces="schnittstellen",datastores="datenspeicher",infrastructure="infrastruktur",contracts="vertraege",tsa_services="tsa_leistungen"),
"fr": dict(applications="applications",interfaces="interfaces_applicatives",datastores="bases_de_donnees",infrastructure="infrastructure",contracts="contrats",tsa_services="services_tsa"),
"es": dict(applications="aplicaciones",interfaces="interfaces",datastores="almacenes_datos",infrastructure="infraestructura",contracts="contratos",tsa_services="servicios_tsa"),
"it": dict(applications="applicazioni",interfaces="interfacce",datastores="archivi_dati",infrastructure="infrastruttura",contracts="contratti",tsa_services="servizi_tsa"),
"pt": dict(applications="aplicacoes",interfaces="interfaces",datastores="bases_dados",infrastructure="infraestrutura",contracts="contratos",tsa_services="servicos_tsa"),
"sv": dict(applications="applikationer",interfaces="granssnitt",datastores="datalager",infrastructure="infrastruktur",contracts="avtal",tsa_services="tsa_tjanster"),
"nl": dict(applications="applicaties",interfaces="koppelingen",datastores="gegevensopslag",infrastructure="infrastructuur",contracts="contracten",tsa_services="tsa_diensten"),
}
ENUM_COLS = {"scope", "assignable", "change_of_control"}
BUILTIN = ["en", "de", "fr", "es"]; LANG_B = ["it", "nl"]; LANG_C = ["pt", "sv"]   # BUILTIN languages are in the lexicon; B and C are not

def make_variant(src, out, lang, layout="standard", seed=0):
    """returns truth = {'tables': {table: filename}, 'columns': {(filename, header): canonical}, 'enum': {col: {norm_label: class}}}"""
    from separation_planner.textutil import norm
    rnd = random.Random(f"{lang}-{layout}-{seed}"); src, out = pathlib.Path(src), pathlib.Path(out)
    if out.exists(): shutil.rmtree(out)
    out.mkdir(parents=True)
    delim = "," if lang == "en" else ";"; listsep = ";" if lang == "en" else "|"; dec = lang != "en"
    truth = {"tables": {}, "columns": {}, "enum": {}}
    for tf in sorted(src.glob("*.csv")):
        table = tf.stem
        if layout == "adjacency" and table == "interfaces": continue
        rows = _rows(tf)
        cols = list(rows[0].keys())
        if layout == "adjacency" and table == "applications":
            prov = {}
            for r in _rows(src / "interfaces.csv"): prov.setdefault(r["consumer"], []).append(r["provider"])
            for r in rows: r["depends_on"] = listsep.join(prov.get(r["app_id"], []))
            cols.append("depends_on")
        order = cols[:]; rnd.shuffle(order)
        if table == "interfaces" and order.index("provider") > order.index("consumer"):
            i, j = order.index("provider"), order.index("consumer"); order[i], order[j] = order[j], order[i]
        rnd.shuffle(rows)
        fname = FILES[lang].get(table, table) + ".csv"; truth["tables"][table] = fname
        hdr = [H[lang].get(c, c) for c in order]
        for c, h in zip(order, hdr): truth["columns"][(fname, h)] = c
        with open(out / fname, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f, delimiter=delim); w.writerow(hdr)
            for r in rows:
                line = []
                for c in order:
                    v = r[c]
                    if c in ENUM_COLS and v in E[lang]: v = E[lang][v]
                    if c in ("users", "covers", "supports", "depends_on"): v = v.replace(";", listsep)
                    if dec and c in ("annual_cost_keur", "monthly_cost_keur") and v: v = f"{float(v):.1f}".replace(".", ",")
                    line.append(v)
                w.writerow(line)
    # exact enum truth: label -> class
    en = {"scope": ["carve", "retain", "shared"], "assignable": ["yes", "no", "consent"], "change_of_control": ["yes", "no"]}
    truth["enum"] = {c: {norm(E[lang].get(v, v)): v for v in vals} for c, vals in en.items()}
    return truth
