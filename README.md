# vigia-cinefy

Avisa no iPhone (app Bark) quando sai um vídeo novo no canal do Coringa no [Cinefy](https://cinefy.gg/coringa).

- Roda no GitHub Actions a cada 5 min (`.github/workflows/vigia.yml`).
- Lê a API pública que a própria página usa: `GET https://api.cinefy.gg/v2/channels/coringa/videos?limit=10`.
- `vistos.json`: vídeos já avisados. `lancamentos.csv`: hora de publicação × hora em que o vigia viu.
- Segredo `BARK_KEY`: a chave do Bark. Sem ela, o vigia só registra.
- Teste: Actions → Vigia do Cinefy → Run workflow → marcar "teste".
