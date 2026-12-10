"""Cota SerpApi esgotada vira pausa, não falha. Sem rede, sem chave real."""
from dataclasses import replace

from app.config import Settings
from app.db import Database
from app.monitor import Monitor


class FakeProvider:
    def account(self):
        return {
            'plan_name': 'Free Plan',
            'searches_per_month': 250,
            'plan_searches_left': 0,
            'this_month_usage': 250,
            'account_rate_limit_per_hour': 100,
            'this_hour_searches': 0,
            'last_hour_searches': 0,
            'plan_renewal_date': '2026-12-22',
        }

    def search(self, *args, **kwargs):
        raise AssertionError('search() não deve ser chamado com a cota zerada')


def test_scan_once_quota_exhausted_returns_paused_status(tmp_path):
    db = Database(str(tmp_path / 'quota.sqlite3'))
    settings = replace(Settings(), serpapi_key='fake-key-para-teste')
    monitor = Monitor(db, settings, provider=FakeProvider())
    result = monitor.scan_once()
    assert result['status'] == 'cota_esgotada'
    assert 'Cota mensal gratuita insuficiente' in result['message']


def test_cloud_runner_quota_status_exits_zero(monkeypatch):
    from app import cloud_runner

    monkeypatch.setattr(cloud_runner.settings, 'serpapi_key', 'fake-key-para-teste')
    monkeypatch.setattr(cloud_runner, 'should_scan', lambda: (True, 'Slot disponível'))
    monkeypatch.setattr(cloud_runner.monitor, 'scan_once',
                        lambda destination=None: {'status': 'cota_esgotada',
                                                  'message': 'Cota mensal gratuita insuficiente para a próxima consulta'})
    monkeypatch.setattr(cloud_runner.db, 'requests_in_30d', lambda: 0)
    assert cloud_runner.main(['--destination', 'auto']) == 0
