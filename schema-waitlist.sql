-- Extensão da v2; o schema public do CRM original permanece intacto.
CREATE TABLE crm_v2.lista_espera (
    id varchar(20) PRIMARY KEY,
    "clinicaId" integer NOT NULL REFERENCES crm_v2.clinicas(id),
    "patientId" varchar(20) NOT NULL REFERENCES crm_v2.patients(id),
    "profissionalId" integer REFERENCES crm_v2.profissionais(id),
    procedure varchar(120) NOT NULL,
    preferencia varchar(200) NOT NULL,
    notes varchar(1000) NOT NULL,
    "duracaoMinutos" integer NOT NULL,
    contatado boolean NOT NULL,
    created_at timestamp without time zone NOT NULL,
    updated_at timestamp without time zone NOT NULL,
    CONSTRAINT uq_espera_clinica_paciente UNIQUE ("clinicaId", "patientId")
);
CREATE INDEX ix_espera_clinica_ordem ON crm_v2.lista_espera ("clinicaId", created_at, id);
CREATE INDEX ix_espera_paciente ON crm_v2.lista_espera ("patientId");
CREATE INDEX ix_espera_profissional ON crm_v2.lista_espera ("profissionalId");
ALTER TABLE crm_v2.lista_espera OWNER TO crm_v2_app;
ALTER TABLE crm_v2.lista_espera ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON crm_v2.lista_espera FROM PUBLIC, anon, authenticated;
