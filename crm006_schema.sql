BEGIN;
CREATE TABLE crm_v2.cadastros_historicos (
 id VARCHAR(20) PRIMARY KEY,
 clinica_id INTEGER NOT NULL REFERENCES crm_v2.clinicas(id),
 origem_chave VARCHAR(32) NOT NULL,
 nome VARCHAR(150) NOT NULL,
 prontuario VARCHAR(30) NOT NULL,
 prontuario_normalizado VARCHAR(30) NOT NULL,
 estado VARCHAR(16) NOT NULL DEFAULT 'provisorio',
 criado_por INTEGER NOT NULL,
 criado_em TIMESTAMP NOT NULL,
 revisado_por INTEGER,
 revisado_em TIMESTAMP,
 paciente_id VARCHAR(20) REFERENCES crm_v2.patients(id) ON DELETE SET NULL,
 CONSTRAINT uq_historicos_origem UNIQUE(clinica_id, origem_chave),
 CONSTRAINT ck_historicos_estado CHECK(estado IN ('provisorio','confirmado','cancelado'))
);
CREATE UNIQUE INDEX uq_historicos_prontuario_aberto
 ON crm_v2.cadastros_historicos(clinica_id,prontuario_normalizado) WHERE estado='provisorio';
ALTER TABLE crm_v2.cadastros_historicos ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON crm_v2.cadastros_historicos FROM PUBLIC;
GRANT SELECT, INSERT, UPDATE ON crm_v2.cadastros_historicos TO crm_v2_app;
CREATE POLICY historicos_api ON crm_v2.cadastros_historicos
 TO crm_v2_app USING (true) WITH CHECK (true);
COMMIT;
