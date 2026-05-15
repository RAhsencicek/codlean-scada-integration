# Codlean SCADA Integration

Bu repo, `codleanMES` ana sisteminin urettigi makine risklerini, veri sagligini ve lokal AI durumunu SCADA tarafinin kolayca cekebilecegi sade REST API formatina cevirir.

Ana fikir:

```text
codleanMES dashboard/API
        |
        | detayli risk + sensor + AI verisi
        v
codlean-scada-integration
        |
        | sade SCADA JSON
        v
SCADA ekranlari
```

Bu repo yeni bir dashboard degildir. Gorevi, ana sistem ile SCADA arasinda temiz bir ara katman olmaktir.

## Neden Ayrı Repo?

- Ana `codleanMES` projesi veri toplama, risk skoru, ML/XAI, ajanlar ve lokal AI tarafini yonetir.
- Bu repo sadece entegrasyon API'sidir.
- SCADA ekibi dashboard'un ic yapisini bilmeden sade endpointlerden veri cekebilir.
- Ana proje bozulmadan SCADA ihtiyaclarina gore gelistirme yapilabilir.

## Kurulum

```bash
cd /Users/mac/codlean-scada-integration
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Varsayilan ayar:

```env
CODLEAN_MES_BASE_URL=http://localhost:5001
SCADA_API_TOKEN=
CODLEAN_MES_TIMEOUT_SEC=8
CODLEAN_MES_LLM_TIMEOUT_SEC=75
SCADA_HOST=127.0.0.1
SCADA_PORT=8100
```

`SCADA_API_TOKEN` bos kalirsa lokal gelistirme icin auth kapali olur. Ortak kullanima acarken token doldurulmalidir.

## Calistirma

Once ana proje calisiyor olmali:

```bash
cd /Users/mac/codleanMES
./sistem_baslat.sh
```

Sonra SCADA entegrasyon servisini baslat:

```bash
cd /Users/mac/codlean-scada-integration
source venv/bin/activate
uvicorn app.main:app --host 127.0.0.1 --port 8100 --reload
```

Tarayicida otomatik API dokumani:

```text
http://127.0.0.1:8100/docs
```

## Endpointler

| Endpoint | Ne Ise Yarar? |
| --- | --- |
| `GET /health` | Entegrasyon servisi, ana Codlean MES ve lokal AI sagligini gosterir |
| `GET /scada/fleet` | Tum filo icin ozet + makineler |
| `GET /scada/machines` | SCADA'ya uygun tum makine listesi |
| `GET /scada/machines/HPR001` | Tek makine icin SCADA payload |
| `GET /scada/machines/HPR001/ai-insight` | Tek makine icin lokal LLM/Usta Basi yorumu |
| `GET /scada/alerts` | Riskli veya kritik sensoru olan makineler |

## Ornek Tek Makine Cevabi

```json
{
  "machine_id": "HPR001",
  "scada_machine_code": "HPR001",
  "machine_type": "Dikey Pres",
  "execution": "RUNNING",
  "severity": "YUKSEK",
  "risk_score": 68.0,
  "critical_sensors": [
    {
      "key": "oil_tank_temperature",
      "label": "Yag Sicakligi",
      "value": 44.2,
      "unit": "C",
      "status": "warn",
      "percent_of_limit": 98.0
    }
  ],
  "diagnosis_summary": "HPR001 YUKSEK seviyesinde; one cikan parametre Yag Sicakligi=44.2 C.",
  "recommended_action": "Yag Sicakligi parametresini ve ilgili hat/sogutma/basinc bilesenlerini kontrol edin.",
  "data_health": {
    "level": "CANLI",
    "mode": "live"
  },
  "ai_health": {
    "status": "local_ai_ready",
    "mode": "offline_only",
    "model": "llama3.1:8b"
  },
  "generated_at": "2026-05-15T15:20:00"
}
```

## SCADA Makine Kod Eslestirmesi

Ilk surumde Codlean kodu ile SCADA kodu aynidir:

```text
HPR001 -> HPR001
HPR002 -> HPR002
```

SCADA ekibi farkli kodlar paylasirsa `app/mapping.py` icindeki mapping guncellenir.

## LLM Ciktilari Nasil Alinir?

Temel endpointler hizli cevap vermek icin risk, sensor ve aksiyon ozetini deterministik olarak uretir. Gercek lokal LLM/Usta Basi metni ayri endpointten alinir:

```bash
curl "http://127.0.0.1:8100/scada/machines/HPR001/ai-insight"
```

Ozel soru sormak icin:

```bash
curl "http://127.0.0.1:8100/scada/machines/HPR001/ai-insight?question=Bu%20makinede%20bugun%20neye%20dikkat%20etmeliyiz"
```

Bu endpoint ana `codleanMES` sistemindeki `/api/ask` hattini kullanir. Yani cevap lokal Ollama/LLM tarafindan uretilir ve `ai_status` icinde model/provider bilgisi de doner. Lokal LLM yavas olabilecegi icin bu endpoint temel makine endpointlerinden daha uzun surebilir.

Normal veri okuma timeout'u `CODLEAN_MES_TIMEOUT_SEC`, LLM yorumu timeout'u ise `CODLEAN_MES_LLM_TIMEOUT_SEC` ile ayridir. Boylece SCADA'nin hizli durum ekranlari yavaslamaz, ama AI yorumu icin yeterli sure taninir.

## Auth Kullanimi

`.env` icinde token verildiyse:

```env
SCADA_API_TOKEN=replace_with_scada_token
```

SCADA isteklerinde header gerekir:

```bash
curl http://127.0.0.1:8100/scada/fleet \
  -H "Authorization: Bearer replace_with_scada_token"
```

## Ilk Surum Kapsami

- Pull model kullanilir: SCADA bu API'den veri ceker.
- Push, MQTT, OPC UA henuz yoktur.
- Lokal AI cevabi ana `codleanMES` tarafinda uretilir.
- Bu servis AI calistirmaz; sadece ana sistemden gelen sonucu SCADA'ya uygun hale getirir.
