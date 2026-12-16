# WakeProof ☀️∫

Sveglia per Android che si spegne solo risolvendo problemi di matematica e ingegneria.

## Cosa fa

- **Sveglie stile Samsung**: rulli per ora e minuti, giorni della settimana, data specifica dal calendario, nome, volume, volume crescente, vibrazione, posticipa (intervallo e numero di volte).
- **Suoneria a scelta**: qualsiasi file audio del telefono (MP3, M4A, OGG…) oppure le suonerie di sistema, con anteprima.
- **1012 domande a risposta multipla** in 8 argomenti e 3 livelli (Facile, Medio, Impegnativo): equazioni di primo grado, equazioni di secondo grado, sistemi, trigonometria, goniometria, derivate, integrali semplici, termodinamica di base. Le risposte giuste sono calcolate dal generatore; quelle sbagliate sono errori tipici (segno sbagliato, funzione sbagliata, regola dimenticata).
- **Niente ripetizioni**: l'app ricorda i problemi già usciti e ricomincia solo quando li hai visti tutti.
- **Meccaniche anti-pigrizia**:
  - ogni *posticipa* aggiunge un problema in più alla sfida successiva;
  - "Cambia problema" si può fare, ma costa +1 problema;
  - se sbagli vedi la risposta giusta ed esce una domanda nuova, quindi tirare a indovinare non conviene;
  - mentre digiti il volume scende per qualche secondo, poi torna su se ti fermi;
  - il tasto indietro è bloccato durante la sveglia.
- **Statistiche**: problemi risolti, giorni di fila senza posticipare, record di velocità.
- **Allenamento**: prova la sfida quando vuoi, senza sveglia.

## Come ottenere l'APK (senza installare niente sul PC)

1. Crea un account su [github.com](https://github.com) (gratis) e un **nuovo repository** (anche privato).
2. Carica tutto il contenuto di questa cartella nel repository (da browser: *Add file → Upload files*, trascina tutti i file e le cartelle, compresa `.github`).
   - Se la cartella `.github` non viene caricata trascinandola, crea a mano il file `.github/workflows/build-apk.yml` con *Add file → Create new file* e incolla il contenuto.
3. Vai nella scheda **Actions**: parte da sola la compilazione "Build APK" (circa 5 minuti).
4. Quando è verde, apri l'esecuzione e scarica l'artifact **WakeProof-apk** (uno zip con dentro l'APK).
5. Copia l'APK sul telefono, aprilo e consenti "Installa app sconosciute" per il browser o il file manager.

## In alternativa con Android Studio

Apri la cartella con Android Studio (versione Ladybug o più recente), aspetta la sincronizzazione Gradle, poi *Build → Build App Bundle(s)/APK(s) → Build APK(s)*.

## Primo avvio sul Samsung

- Concedi il permesso **notifiche** (serve per mostrare la sfida a schermo bloccato).
- Se in alto compare un avviso rosso, toccalo e concedi il permesso indicato (schermo intero o allarmi esatti).
- Consigliato: *Impostazioni → Batteria → Limiti utilizzo in background* → togli WakeProof da "App in sospensione" / "In sospensione profonda". Le sveglie usano `setAlarmClock` (come l'orologio di sistema) e di norma funzionano lo stesso, ma così sei più tranquillo.
- Fai una prova: imposta una sveglia tra 2 minuti e blocca il telefono.

## Personalizzare le domande

Le domande stanno in `app/src/main/assets/quiz.json`. Il generatore è `tools/geneasy.py` (Python + SymPy; usa alcune funzioni di `tools/genquiz.py`, che è il vecchio generatore di problemi difficili). Puoi cambiare quante domande per livello (`QUOTA`), modificare o aggiungere domande di teoria (lista `CONCEPTS`) e rilanciarlo:

```
pip install sympy
python3 tools/geneasy.py app/src/main/assets/quiz.json
```

Formato di una domanda: `{"t":"m","q":"testo","e":"formula su più righe (opzionale)","o":["corretta","sbagliata1","sbagliata2","sbagliata3"],"c":"categoria","d":livello}`. La prima opzione è quella giusta: l'app le mescola.
