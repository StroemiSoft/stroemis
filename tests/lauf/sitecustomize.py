"""Nur im Testlauf (scripts/tests.py setzt PYTHONPATH auf diesen Ordner): Passwörter mit billigem PBKDF2 (eine Runde)
statt scrypt hashen. Python lädt sitecustomize beim Start jedes Prozesses mit diesem PYTHONPATH, bevor die Testdatei
die App importiert – app/auth.py und app/api_admin.py holen sich dann schon die schnelle Fassung. Grund: Die Suite legt
Hunderte Konten an, und scrypt kostet je Hash rund 0,13 s – in test_material_mangel waren das 65 von 159 s. Geprüft wird
weiter dasselbe (check_password_hash erkennt das Verfahren am Hash); die App selbst und die Produktion bleiben bei scrypt.
Prozesse mit „python -S“ laden sitecustomize nicht und hashen wie die Produktion."""
try:
    import werkzeug.security as _ws
except ImportError:          # ein Python ohne die Pakete der App (etwa ein Hilfsprozess): nichts zu tun
    pass
else:
    _echt = _ws.generate_password_hash

    def _schnell(password, method="pbkdf2:sha256:1", salt_length=16):
        return _echt(password, method="pbkdf2:sha256:1", salt_length=salt_length)

    _ws.generate_password_hash = _schnell
