import copy
import json
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from fastapi import HTTPException
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

import main
import models as m
from backup_service import GROUPS, export_records, include_files, restore_records


class RegressionTests(unittest.TestCase):
    def test_historical_form_saves_atomically_and_preserves_provenance(self):
        historic = main.criar_historico_provisorio(main.HistoricoIn(
            nome="Cadastro Sintetico", prontuario="0051", origem_chave="a"*32), None)
        hid = historic["id"]
        main.salvar_transcricao_historica(hid, main.TranscricaoHistoricaIn(
            fonte_sha256="b"*64, pagina=2, campos={"telefone": ["1111", "2222"]}), None)
        previous = next(row for row in main.consultar_evidencias(hid, None) if row["valor"] == "1111")
        data = main.FormularioCadastralHistorico(alteracoes=[
            {"campo":"telefone","valor":"3333","evidencia_id":previous["id"],"valor_anterior":"1111"},
            {"campo":"email","valor":"historico@example.test"},
            {"campo":"cpf","valor":"123.456.789-00"},
        ])
        self.assertEqual(main.salvar_formulario_historico(hid, data, None)["estado"], "provisorio")
        rows = {row["valor"]:row for row in main.consultar_evidencias(hid, None)}
        self.assertEqual(set(rows), {"2222","3333","historico@example.test","123.456.789-00"})
        self.assertEqual((rows["3333"]["id"], rows["3333"]["fonte_sha256"], rows["3333"]["pagina"]),
                         (previous["id"], "b"*64, 2))
        self.assertEqual(rows["historico@example.test"]["fonte_sha256"], "")
        with self.sessions() as db:
            existing = db.get(m.Paciente, "p1")
            existing.cpf = "12345678900"
            db.commit()
        combined = main.FormularioCadastralHistorico(identidade_confirmada=True,
            alteracoes=[{"campo":"rg","valor":"555"}])
        self.error(409, main.salvar_formulario_historico, hid, combined, None)
        self.assertEqual(len(main.consultar_evidencias(hid, None)), 4)
        with self.sessions() as db:
            existing = db.get(m.Paciente, "p1")
            existing.cpf = ""
            db.commit()
        saved = main.salvar_formulario_historico(hid, combined, None)
        clinical = json.loads(main.dados_historicos_do_paciente(saved["paciente_id"], None).body)
        self.assertEqual({row["valor"] for row in clinical}, {*rows, "555"})
        patient = next(row for row in main.list_patients(None) if row["id"] == saved["paciente_id"])
        self.assertTrue(patient["automacoesSuspensas"])
        self.assertIn(patient["phone"], {"2222", "3333"})
        self.assertEqual({patient["phone"], *patient["telefonesAlternativos"]}, {"2222", "3333"})
        self.assertEqual(patient["camposHistoricos"]["phone"], "historico_legivel")
        self.assertEqual(main.salvar_formulario_historico(hid, combined, None), saved)

    def test_historical_management_incorporation_and_cancellation(self):
        def create(name, chart, key):
            return main.criar_historico_provisorio(main.HistoricoIn(
                nome=name, prontuario=chart, origem_chave=key*32), None)["id"]

        hid = create("Ficha Sintetica", "0071", "a")
        pending = create("Pendente Sintetico", "0072", "c")
        fields = {field: [f"Valor {field}"] for field in main.CAMPOS_HISTORICOS}
        fields["cpf"] = ["123.456.789-00"]
        fields["telefone"] = ["(11) 5555-0130", "5555-0131"]
        fields["nascimento"] = ["13/07/1989"]
        fields["ultima_visita"] = ["2025-10-20"]
        source = {"fonte_sha256": "d"*64, "pagina": 2}
        main.salvar_transcricao_historica(hid, main.TranscricaoHistoricaIn(**source, campos=fields), None)
        main.inserir_evidencia(pending, main.EvidenciaHistoricaIn(**source, estado="candidato_duvidoso",
                                campo="telefone", valor="5555-0132"), None)
        def results(q="", filtro="todos"):
            return json.loads(main.listar_gestao_historica(None, q, filtro).body)
        self.assertEqual([row["id"] for row in results("1155550130", "preenchidos")], [hid])
        self.assertEqual([row["id"] for row in results("sintética")], [hid])
        self.assertEqual([row["id"] for row in results("0072", "pendentes")], [pending])
        self.assertEqual(results(filtro="incompletos"), [])
        review = main.HistoricoRevisaoIn(identidade_confirmada=True)
        with self.sessions() as db:
            p = db.get(m.Paciente, "p1")
            p.cpf = "12345678900"
            db.commit()
        self.error(409, main.confirmar_historico_provisorio, hid, review, None)
        self.assertEqual(len(main.list_patients(None)), 1)
        before = main.consultar_evidencias(hid, None)
        main.confirmar_evidencia(hid, before[0]["id"], main.EvidenciaConfirmacaoIn(confirmado_pelo_paciente=True), None)
        before = json.loads(json.dumps(main.consultar_evidencias(hid, None), default=lambda d: d.isoformat()))
        with self.sessions() as db:
            p = db.get(m.Paciente, "p1")
            p.cpf = ""
            db.commit()
        pid = main.confirmar_historico_provisorio(hid, review, None)["paciente_id"]
        self.assertEqual(json.loads(main.dados_historicos_do_paciente(pid, None).body), before)
        patient = next(row for row in main.list_patients(None) if row["id"] == pid)
        self.assertEqual(patient["numProntuario"], "0071")
        self.assertTrue(patient["automacoesSuspensas"])
        self.assertEqual({patient["phone"], *patient["telefonesAlternativos"]}, set(fields["telefone"]))
        self.assertEqual((patient["email"], patient["lastVisit"], patient["birth"]), ("Valor email", "2025-10-20", "1989-07-13"))
        self.assertEqual((patient["cpf"], patient["rg"], patient["enderecoResidencial"], patient["respNome"]),
                         ("123.456.789-00", "Valor rg", "Valor endereco", "Valor responsavel"))
        self.assertEqual(main.confirmar_historico_provisorio(hid, review, None)["paciente_id"], pid)
        self.assertEqual(len(main.list_patients(None)), 2)
        main.cancelar_historico_provisorio(pending, None)
        self.assertEqual(results(), [])
        with self.sessions() as db:
            self.assertEqual(db.query(m.EvidenciaHistorica).filter_by(historico_id=pending).count(), 1)
        self.who.clinicaId = 2
        self.error(404, main.dados_historicos_do_paciente, pid, None)

    def test_online_history_correction_and_workstation_are_isolated(self):
        historic = main.criar_historico_provisorio(main.HistoricoIn(
            nome="Nome Sintetico", prontuario="444", origem_chave="b"*32), None)
        hid = historic["id"]
        source = {"fonte_sha256": "a"*64, "pagina": 1}
        def workstation(phone):
            main.salvar_transcricao_historica(hid, main.TranscricaoHistoricaIn(
                **source, campos={"telefone": [phone], "rg": ["123"]}), None)
        workstation("1111")
        existing = main.consultar_evidencias(hid, None)
        phone = next(row for row in existing if row["campo"] == "telefone")
        correction = main.RevisaoHistoricaOnline(**source, campo="telefone", valor="2222",
            valor_anterior="1111", evidencia_id=phone["id"])
        changed = main.revisar_evidencia_online(hid, correction, None)
        self.assertEqual(changed["id"], phone["id"])
        self.assertEqual(changed["origem"], "manual_online")
        self.error(409, main.revisar_evidencia_online, hid, correction, None)
        supplement = main.RevisaoHistoricaOnline(**source, campo="email", valor="teste@example.test")
        first = main.revisar_evidencia_online(hid, supplement, None)
        self.assertEqual(first["id"], main.revisar_evidencia_online(hid, supplement, None)["id"])
        workstation("3333")
        rows = main.consultar_evidencias(hid, None)
        self.assertEqual({row["valor"] for row in rows}, {"2222", "3333", "123", "teste@example.test"})
        self.assertTrue(all(row["estado"] == "historico_legivel" and row["fonte_sha256"] == "a"*64 for row in rows))
        with self.sessions() as db:
            self.assertEqual(db.get(m.CadastroHistorico, hid).estado, "provisorio")
            self.assertEqual(db.query(m.Paciente).count(), 2)
        self.who.clinicaId = 2
        self.error(404, main.consultar_evidencias, hid, None)
        self.error(404, main.revisar_evidencia_online, hid, supplement, None)
        self.who.isSuperAdmin = self.who.isClinicaAdmin = False
        self.error(403, main.consultar_evidencias, hid, None)

    def test_health_does_not_query_database(self):
        from starlette.requests import Request
        async def next_handler(request):
            return main.health()
        with patch.object(main, 'SessionLocal', side_effect=AssertionError('Health consultou banco')):
            response = main.health()
            coroutine = main.auth_middleware(Request({'type':'http','method':'GET','path':'/api/health','headers':[]}), next_handler)
            try:
                coroutine.send(None)
                self.fail('Health tentou aguardar uma operação externa')
            except StopIteration as completed:
                through_middleware = completed.value
        self.assertEqual(response.status_code, 200)
        self.assertEqual(through_middleware.status_code, 200)
        self.assertEqual(response.headers['cache-control'], 'no-store')

    def test_startup_seeds_settings_in_batch_without_overwriting(self):
        import database
        with self.sessions() as db:
            db.add(m.Config(clinicaId=1, key='inactivityMonths', value='12'))
            db.commit()
        statements=[]
        def track(conn, cursor, statement, parameters, context, many):
            if statement.lstrip().upper().startswith('SELECT'):
                statements.append(statement)
        event.listen(self.engine, 'before_cursor_execute', track)
        try:
            with patch.object(database, 'engine', self.engine), patch.object(database, 'SessionLocal', self.sessions), patch.object(database, 'DATABASE_URL', ''):
                database.init_db()
            self.assertEqual(len(statements), 2)
            with self.sessions() as db:
                self.assertEqual(db.get(m.Config, (1,'inactivityMonths')).value, '12')
                self.assertEqual(db.get(m.Config, (2,'inactivityMonths')).value, database.DEFAULT_SETTINGS['inactivityMonths'])
        finally:
            event.remove(self.engine, 'before_cursor_execute', track)

    def test_waitlist_validation_scope_and_duplicates(self):
        self.error(404, main.create_waitlist, main.ListaEsperaIn(patientId="p2"), None)
        self.error(404, main.create_waitlist, main.ListaEsperaIn(patientId="p1", profissionalId=2), None)
        entry = main.create_waitlist(main.ListaEsperaIn(patientId="p1", profissionalId=1), None)
        self.error(409, main.create_waitlist, main.ListaEsperaIn(patientId="p1"), None)
        self.assertEqual(len(main.list_waitlist(None)), 1)
        self.who.clinicaId = 2
        self.assertEqual(main.list_waitlist(None), [])
        self.error(404, main.update_waitlist, entry["id"], main.ListaEsperaIn(patientId="p2"), None)
        self.error(404, main.delete_waitlist, entry["id"], None)

    def test_waitlist_booking_is_atomic_and_cannot_be_reused(self):
        entry = main.create_waitlist(main.ListaEsperaIn(patientId="p1", profissionalId=1), None)
        data = main.ConsultaIn(patientId="p1", profissionalId=1, date="2026-10-04", time="10:15", waitlistId=entry["id"])
        self.error(409, main.create_appointment, data, None)
        self.assertEqual(len(main.list_waitlist(None)), 1)
        data.time = "14:00"
        appt = main.create_appointment(data, None)
        self.assertEqual(appt["patientId"], "p1")
        self.assertEqual(main.list_waitlist(None), [])
        self.error(409, main.create_appointment, data, None)

    def test_quick_status_is_scoped_and_updates_visit_atomically(self):
        self.who.clinicaId = 2
        self.error(404, main.quick_appointment_status, "a1", main.StatusConsultaIn(status="chegou", expectedStatus="agendado"), None)
        self.who.clinicaId = 1
        self.error(409, main.quick_appointment_status, "a1", main.StatusConsultaIn(status="chegou", expectedStatus="confirmado"), None)
        main.quick_appointment_status("a1", main.StatusConsultaIn(status="chegou", expectedStatus="agendado"), None)
        main.quick_appointment_status("a1", main.StatusConsultaIn(status="concluido", expectedStatus="chegou"), None)
        with self.sessions() as db:
            self.assertEqual(db.get(m.Paciente, "p1").lastVisit, "2026-10-04")

    def test_waitlist_backup_roundtrip_and_older_backup(self):
        main.create_waitlist(main.ListaEsperaIn(patientId="p1", profissionalId=1, preferencia="À tarde"), None)
        with self.sessions() as db:
            data = export_records(db, 1)
        with self.sessions() as db:
            restore_records(db, 2, data, lambda *_: None, lambda _: None)
            entry = db.query(m.ListaEspera).filter_by(clinicaId=2).one()
            self.assertNotEqual(entry.patientId, "p1")
            self.assertEqual(entry.preferencia, "À tarde")
        data.pop("lista_espera")
        with self.sessions() as db:
            restore_records(db, 2, data, lambda *_: None, lambda _: None, dry_run=True)

    def test_prontuario_duplicates_normalize_and_preserve_tenant_scope(self):
        with self.sessions() as db:
            db.get(m.Paciente, "p1").numProntuario = " 001 "
            db.commit()
        self.error(409, main.create_patient, main.PacienteIn(name="Duplicado", numProntuario="1"), None)
        main.update_patient("p1", main.PacienteIn(name="Teste", numProntuario="001"), None)
        self.who.clinicaId = 2
        main.create_patient(main.PacienteIn(name="Outra clínica", numProntuario="1"), None)

    def test_appearance_settings_are_isolated_by_clinic(self):
        main.save_settings({"themePrimary": "#29a8f5"}, None)
        self.assertEqual(main.get_settings(None)["themePrimary"], "#29a8f5")
        self.who.clinicaId = 2
        self.assertNotIn("themePrimary", main.get_settings(None))
        main.save_settings({"themePrimary": "#ff0000"}, None)
        self.who.clinicaId = 1
        self.assertEqual(main.get_settings(None)["themePrimary"], "#29a8f5")

    def test_appearance_requires_admin_and_valid_colors(self):
        self.error(422, main.save_settings, {"themePrimary": "red;display:none"}, None)
        self.assertNotIn("themePrimary", main.get_settings(None))
        self.who.isSuperAdmin = False
        self.who.isClinicaAdmin = False
        self.error(403, main.save_settings, {"themeSidebar": "#000000"}, None)

    def setUp(self):
        self.engine = create_engine("sqlite:///:memory:")
        @event.listens_for(self.engine, "connect")
        def enforce_fks(connection, _):
            connection.execute("PRAGMA foreign_keys=ON")
        m.Base.metadata.create_all(self.engine)
        self.sessions = sessionmaker(self.engine)
        self.who = SimpleNamespace(id=1, clinicaId=1, isSuperAdmin=True, isClinicaAdmin=True)
        self.patches = [patch.object(main, "SessionLocal", self.sessions),
                        patch.object(main, "_usuario_logado", lambda _: self.who)]
        for p in self.patches:
            p.start()
        with self.sessions() as db:
            db.add_all([m.Clinica(id=1, nome="A"), m.Clinica(id=2, nome="B")])
            db.flush()
            db.add_all([m.Paciente(id="p1", clinicaId=1, name="Teste"), m.Paciente(id="p2", clinicaId=2, name="Outra clínica"),
                        m.Profissional(id=1, clinicaId=1, nome="Dentista"), m.Profissional(id=2, clinicaId=2, nome="Outro")])
            db.flush()
            db.add_all([m.Consulta(id="a1", clinicaId=1, patientId="p1", profissionalId=1, date="2026-10-04", time="10:00"),
                        m.Lancamento(id="l1", clinicaId=1, patientId="p1", valor=10000, vencimento="2026-10-04"),
                        m.Tarefa(id=1, clinicaId=1, titulo="Teste", patientId="p1")])
            db.commit()

    def tearDown(self):
        for p in reversed(self.patches):
            p.stop()
        self.engine.dispose()

    def error(self, status, fn, *args):
        with self.assertRaises(HTTPException) as caught:
            fn(*args)
        self.assertEqual(caught.exception.status_code, status)

    def test_appointment_cannot_change_to_other_clinic_patient(self):
        self.error(404, main.update_appointment, "a1", main.ConsultaIn(patientId="p2", date="2026-10-04", time="11:00"), None)
        with self.sessions() as db:
            self.assertEqual(db.get(m.Consulta, "a1").patientId, "p1")

    def test_task_cannot_change_to_other_clinic_patient(self):
        self.error(404, main.update_tarefa, 1, main.TarefaIn(titulo="Teste", patientId="p2"), None)

    def test_financial_update_cannot_change_clinic(self):
        self.error(404, main.update_lancamento, "l1", main.LancamentoIn(patientId="p2", valor=10000, vencimento="2026-10-04"), None)

    def test_zero_and_negative_payment_leave_balance_unchanged(self):
        for amount in (0, -1):
            self.error(422, main.receber_lancamento, "l1", main.ReceberIn(valorRecebido=amount), None)
        with self.sessions() as db:
            self.assertIsNone(db.get(m.Lancamento, "l1").pagoEm)
            self.assertEqual(db.get(m.Lancamento, "l1").valor, 10000)

    def test_full_and_partial_payment(self):
        r = main.receber_lancamento("l1", main.ReceberIn(valorRecebido=4000, restanteVencimento="2026-11-04"), None)
        with self.sessions() as db:
            self.assertEqual(db.get(m.Lancamento, r["restanteId"]).valor, 6000)
        main.receber_lancamento(r["restanteId"], main.ReceberIn(), None)

    def test_team_member_cannot_create_or_update_accounts(self):
        self.who.isSuperAdmin = self.who.isClinicaAdmin = False
        data = main.UsuarioIn(nome="Teste", login="teste", senha="12345678")
        self.error(403, main.create_usuario, data, None)
        self.error(403, main.update_usuario, 1, data, None)

    def test_linked_professional_cannot_be_deleted(self):
        self.error(409, main.delete_profissional, 1, None)

    def test_patient_with_history_cannot_be_deleted(self):
        self.error(409, main.delete_patient, "p1", None)

    def test_clinic_with_feedback_deletes_in_fk_order(self):
        with self.sessions() as db:
            db.get(m.Clinica, 2).ativa = False
            user = m.Usuario(clinicaId=2, nome="Equipe", username="equipe", senhaHash="teste")
            db.add(user)
            db.flush()
            db.add(m.FeedbackSAC(id="feedback", clinicaId=2, usuarioId=user.id, categoria="outro", titulo="Teste", mensagem="Teste"))
            db.commit()
        with patch.object(main, "_dump_data", return_value={}), patch.object(main, "_apagar_storage_da_clinica"):
            main.excluir_clinica(2, None)
        with self.sessions() as db:
            self.assertIsNone(db.get(m.Clinica, 2))

    def test_last_admin_cannot_be_deactivated(self):
        with self.sessions() as db:
            admin = m.Usuario(clinicaId=1, nome="Admin", username="admin", senhaHash="teste", isClinicaAdmin=True)
            db.add(admin)
            db.commit()
            uid = admin.id
        self.error(409, main.update_usuario, uid, main.UsuarioIn(nome="Admin", login="admin", ativo=False), None)

    def test_unsafe_client_id_is_rejected(self):
        with self.assertRaises(ValueError):
            main.PacienteIn(id="' onclick='alert(1)", name="Teste")

    def backup(self):
        with self.sessions() as db:
            return include_files(export_records(db, 1), lambda p: (b"imagem", "image/png"))

    def test_backup_roundtrip_remaps_relationships(self):
        data = self.backup()
        with self.sessions() as db:
            result = restore_records(db, 2, data, lambda *a: None, lambda *a: None)
            self.assertEqual(result["patients"], 1)
            imported = db.query(m.Consulta).filter_by(clinicaId=2).one()
            self.assertNotEqual(imported.patientId, "p1")
            self.assertEqual(db.get(m.Paciente, imported.patientId).clinicaId, 2)
            self.assertNotEqual(imported.profissionalId, 1)
            self.assertEqual(db.get(m.Profissional, imported.profissionalId).clinicaId, 2)
            self.error(409, restore_records, db, 2, data, lambda *a: None, lambda *a: None)

    def test_migration_preparation_recovers_missing_groups_without_importable_fake_files(self):
        from prepare_migration import prepare
        snapshot = self.backup()
        legacy = copy.deepcopy(snapshot)
        del legacy["odontograma_marcas"]
        plan = prepare(legacy, snapshot)
        self.assertEqual(plan["summary"]["dryRunRecordsAndLinks"], "passed")
        self.assertFalse(plan["records"]["filesIncluded"])
        self.assertEqual(plan["records"]["files"], {})
        self.assertIn("odontograma_marcas", plan["summary"]["recoveredGroups"])

    def test_migration_preparation_rejects_missing_storage_object(self):
        from prepare_migration import prepare
        snapshot = self.backup()
        snapshot["patients"][0]["fotoPath"] = "missing.jpg"
        with self.assertRaises(ValueError):
            prepare(snapshot, snapshot)

    def test_migration_preparation_rejects_mixed_clinics(self):
        from prepare_migration import prepare
        snapshot = self.backup()
        snapshot["appointments"][0]["clinicaId"] = 2
        with self.assertRaises(ValueError):
            prepare(snapshot, snapshot)

    def test_every_clinical_group_roundtrips(self):
        from sqlalchemy import DateTime, Integer
        from datetime import datetime
        with self.sessions() as db:
            for index, (name, model) in enumerate(GROUPS):
                if db.query(model).filter_by(clinicaId=1).count():
                    continue
                values = {"clinicaId": 1}
                for column in model.__table__.columns:
                    if column.name == "clinicaId" or column.nullable or column.default is not None:
                        continue
                    if column.primary_key and isinstance(column.type, Integer):
                        continue
                    references = {"patientId": "p1", "appointmentId": "a1", "profissionalId": 1,
                                  "orcamentoId": db.query(m.Orcamento.id).filter_by(clinicaId=1).scalar(),
                                  "modeloId": db.query(m.AnamneseModelo.id).filter_by(clinicaId=1).scalar()}
                    if column.name in references:
                        value = references[column.name]
                        values[column.name] = value[0] if isinstance(value, tuple) else value
                    elif isinstance(column.type, DateTime):
                        values[column.name] = datetime.now()
                    elif isinstance(column.type, Integer):
                        values[column.name] = 1
                    else:
                        values[column.name] = f"v{index}"
                db.add(model(**values))
                db.flush()
            db.commit()
        data = self.backup()
        with self.sessions() as db:
            restore_records(db, 2, data, lambda *a: None, lambda *a: None)
            for name, model in GROUPS:
                count = db.query(model).filter_by(clinicaId=2).count()
                # A clínica destino já tinha um paciente e um profissional.
                self.assertEqual(count, len(data[name]) + (1 if name in ("patients", "profissionais") else 0), name)

    def test_invalid_reference_rolls_back_every_record(self):
        data = self.backup()
        data["appointments"][0]["patientId"] = "p2"
        with self.sessions() as db:
            self.error(422, restore_records, db, 2, data, lambda *a: None, lambda *a: None)
            self.assertEqual(db.query(m.Paciente).filter_by(clinicaId=2).count(), 1)
            self.assertEqual(db.query(m.Profissional).filter_by(clinicaId=2).count(), 1)

    def test_old_or_incomplete_backup_is_rejected(self):
        with self.sessions() as db:
            self.error(422, restore_records, db, 2, {"patients": []}, lambda *a: None, lambda *a: None)
            data = self.backup()
            del data["odontograma_marcas"]
            self.error(422, restore_records, db, 2, data, lambda *a: None, lambda *a: None)

    def test_files_restored_under_new_paths(self):
        with self.sessions() as db:
            db.get(m.Paciente, "p1").fotoPath = "_fotos/1/p1.jpg"
            db.commit()
        data = self.backup()
        calls = []
        with self.sessions() as db:
            restore_records(db, 2, data, lambda *args: calls.append(args), lambda _: None)
            self.assertEqual(len(calls), 1)
            self.assertTrue(calls[0][0].startswith("clinicas/2/imports/"))
            self.assertEqual(calls[0][1], b"imagem")

    def test_external_copy_is_internal_and_uses_new_paths(self):
        data = self.backup()
        data["patients"][0]["fotoPath"] = "source.jpg"
        data["filesIncluded"] = False
        copies = []
        with self.sessions() as db:
            result = restore_records(db, 2, data, lambda *_: self.fail("inline upload"), lambda _: None,
                                     external_copy=lambda *args: copies.append(args),
                                     storage_prefix="clinicas/2/imports/test-run")
            self.assertEqual(result["files"], 1)
            self.assertEqual(copies[0][0], "source.jpg")
            self.assertTrue(copies[0][1].startswith("clinicas/2/imports/test-run/"))

    def test_before_commit_failure_reverts_external_import(self):
        data = self.backup()
        data["patients"][0]["fotoPath"] = "source.jpg"
        deleted = []
        def fail(_):
            raise ValueError("invalid clinic profile")
        with self.sessions() as db:
            self.error(422, lambda: restore_records(db, 2, data, lambda *_: None, deleted.append,
                       external_copy=lambda *_: None, before_commit=fail))
            self.assertEqual(db.query(m.Paciente).filter_by(clinicaId=2).count(), 1)
            self.assertEqual(len(deleted), 1)

    def test_migration_executor_rejects_nonempty_destination(self):
        from execute_migration import execute
        with self.assertRaises(ValueError):
            execute({"records": self.backup()}, {"clinicId": 2}, self.sessions, None)

    def test_nested_anamnese_answers_and_appointment_budget_are_remapped(self):
        import json
        with self.sessions() as db:
            db.add(m.AnamneseModelo(id="model", clinicaId=1, nome="Modelo"))
            db.add(m.Orcamento(id="budget", clinicaId=1, patientId="p1", data="2026-10-04"))
            db.flush()
            db.add(m.AnamnesePergunta(id="question", clinicaId=1, modeloId="model", texto="Pergunta"))
            db.add(m.AnamneseRemota(id="answer", clinicaId=1, patientId="p1", modeloId="model", token="original-token",
                   respostas=json.dumps({"modeloId": "model", "respostasClinicas": {"question": {"resposta": "sim"}}})))
            db.get(m.Consulta, "a1").numOrcamento = "budget"
            db.commit()
        data = self.backup()
        with self.sessions() as db:
            restore_records(db, 2, data, lambda *_: None, lambda _: None)
            answer = db.query(m.AnamneseRemota).filter_by(clinicaId=2).one()
            question = db.query(m.AnamnesePergunta).filter_by(clinicaId=2).one()
            budget = db.query(m.Orcamento).filter_by(clinicaId=2).one()
            values = json.loads(answer.respostas)
            self.assertEqual(values["modeloId"], answer.modeloId)
            self.assertEqual(values["respostasClinicas"], {question.id: {"resposta": "sim"}})
            self.assertEqual(db.query(m.Consulta).filter_by(clinicaId=2).one().numOrcamento, budget.id)

    def test_clinic_logo_uses_saved_path_after_migration(self):
        with self.sessions() as db:
            db.get(m.Clinica, 1).logoPath = "clinicas/1/imports/logo"
            db.commit()
        with patch.object(main, "_sb_signed_url_or_none", lambda path, **_: path):
            self.assertEqual(main.get_clinica(None)["logoUrl"], "clinicas/1/imports/logo")

    def test_import_marker_fits_postgres_column_and_dry_run_rolls_back(self):
        data = self.backup()
        with self.sessions() as db:
            restore_records(db, 2, data, lambda *_: None, lambda _: None, dry_run=True)
            self.assertEqual(db.query(m.Paciente).filter_by(clinicaId=2).count(), 1)
            restore_records(db, 2, data, lambda *_: None, lambda _: None)
            marker = db.query(m.Config).filter(m.Config.clinicaId == 2, m.Config.key.like("_import_%")).one()
            self.assertLessEqual(len(marker.key), m.Config.__table__.c.key.type.length)

    def test_storage_failure_rolls_back_and_cleans_uploaded_files(self):
        with self.sessions() as db:
            db.get(m.Paciente, "p1").fotoPath = "_fotos/1/p1.jpg"
            db.commit()
        data = self.backup()
        deleted = []
        def fail(*_):
            raise RuntimeError("Storage indisponível")
        with self.sessions() as db:
            self.error(422, restore_records, db, 2, data, fail, deleted.append)
            self.assertEqual(db.query(m.Paciente).filter_by(clinicaId=2).count(), 1)
            self.assertEqual(len(deleted), 1)


if __name__ == "__main__":
    unittest.main()
