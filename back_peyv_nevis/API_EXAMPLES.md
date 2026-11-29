# API examples (PowerShell)

Register:
```powershell
Invoke-RestMethod -Method Post http://127.0.0.1:8001/api/auth/register -ContentType 'application/json' -Body (@{email='test@example.com';password='StrongPass123'} | ConvertTo-Json)
```

Login (OAuth2 form):
```powershell
$login = Invoke-RestMethod -Method Post http://127.0.0.1:8001/api/auth/login -ContentType 'application/x-www-form-urlencoded' -Body 'username=test@example.com&password=StrongPass123'
$headers = @{ Authorization = "Bearer $($login.access_token)" }
```

Upload:
```powershell
Invoke-RestMethod -Method Post http://127.0.0.1:8001/api/audio/upload -Headers $headers -Form @{file=Get-Item 'E:\ClassYar\sample.mp3'}
```

History:
```powershell
Invoke-RestMethod http://127.0.0.1:8001/api/history -Headers $headers
```

Download PDF:
```powershell
Invoke-WebRequest 'http://127.0.0.1:8001/api/history/1/download?format=pdf' -Headers $headers -OutFile '.\classyar.pdf'
```
