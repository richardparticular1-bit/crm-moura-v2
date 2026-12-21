BEGIN;
CREATE TABLE crm_v2.evidencias_historicas (
 id VARCHAR(32) PRIMARY KEY,
 historico_id VARCHAR(20) NOT NULL REFERENCES crm_v2.cadastros_historicos(id) ON DELETE CASCADE,
 campo VARCHAR(30) NOT NULL, valor VARCHAR(500) NOT NULL, fonte_sha256 VARCHAR(64) NOT NULL,
 pagina INTEGER NOT NULL CHECK (pagina >= 1),
 estado VARCHAR(30) NOT NULL CHECK (estado IN ('historico_legivel','candidato_duvidoso','confirmado_pelo_paciente')),
 origem VARCHAR(16) NOT NULL DEFAULT 'ocr',
 confirmado_por INTEGER, confirmado_em TIMESTAMP,
 CONSTRAINT uq_evidencia_historica UNIQUE (historico_id,campo,valor,fonte_sha256,pagina,origem)
);
ALTER TABLE crm_v2.evidencias_historicas ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON crm_v2.evidencias_historicas FROM PUBLIC, anon, authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON crm_v2.evidencias_historicas TO crm_v2_app;
CREATE POLICY evidencias_api ON crm_v2.evidencias_historicas TO crm_v2_app USING(true) WITH CHECK(true);
COMMIT;
