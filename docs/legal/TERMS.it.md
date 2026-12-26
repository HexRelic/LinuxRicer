# Condizioni d'uso

Le condizioni per usare LinuxRicer, app gratuita per personalizzare il desktop Linux, e ciò di cui l'autore risponde e non risponde.
LinuxRicer modifica i file di configurazione di altri programmi, quindi leggi la parte sulle tue responsabilità. [English version](TERMS.md).

- 📜 [Prima di tutto la licenza](#prima-di-tutto-la-licenza)
- 🆓 [Gratuità](#gratuità)
- 🎨 [Cosa fa LinuxRicer](#cosa-fa-linuxricer)
- ✋ [Le tue responsabilità](#le-tue-responsabilità)
- 🛡️ [Garanzia e responsabilità](#garanzia-e-responsabilità)
- 🏷️ [Nome e logo](#nome-e-logo)
- 🧩 [Componenti di terzi](#componenti-di-terzi)
- 🔄 [Modifiche](#modifiche)
- 🏛️ [Legge applicabile e foro competente](#legge-applicabile-e-foro-competente)
- 📮 [Contatti](#contatti)

Ultimo aggiornamento: 26 dicembre 2026, per LinuxRicer 1.11.2.

## Prima di tutto la licenza

LinuxRicer è software libero di HexRelic, distribuito con la [GNU General Public License, versione 3 o successiva](../../LICENSE) (GPL). È la GPL a stabilire cosa puoi fare con il programma e il suo codice sorgente: usarlo per qualsiasi scopo, studiarlo, modificarlo e distribuirlo, con o senza modifiche, con la stessa licenza.

Queste condizioni non tolgono né limitano nessuno di questi diritti. Spiegano come funziona l'app, di cosa sei responsabile e di cosa risponde l'autore. Se qualcosa qui sembra in contrasto con la GPL, prevale la GPL. Non devi accettare queste condizioni per eseguire LinuxRicer; descrivono le condizioni alle quali l'autore lo mette a disposizione.

## Gratuità

LinuxRicer non costa nulla, non ha funzioni a pagamento, non mostra pubblicità, non richiede account e non raccoglie dati personali (vedi l'[informativa sulla privacy](PRIVACY.it.md)). Non è fornito nell'ambito di un'attività commerciale. Non c'è alcun contratto a titolo oneroso né obbligo per l'autore di fornire aggiornamenti, assistenza o disponibilità, anche se l'autore cerca di correggere i problemi segnalati.

## Cosa fa LinuxRicer

LinuxRicer scrive file di configurazione, file di tema e impostazioni del desktop per i programmi che scegli, così che abbiano tutti lo stesso aspetto. Mostra ogni modifica in una revisione prima di applicarla, fa un backup del vecchio contenuto di ogni file che modifica e può annullare le proprie modifiche a partire da quei backup.

Annulla può ripristinare solo ciò che è stato salvato. Se disattivi i backup nelle impostazioni, li cancelli, o modifichi tu un file dopo che LinuxRicer lo ha scritto, Annulla potrebbe non riuscire a rimettere tutto esattamente com'era. Alcune modifiche dipendono da altri programmi: un programma può leggere la propria configurazione in modo diverso in una versione successiva, o ignorare un'impostazione scritta da LinuxRicer.

Due funzioni sono disattivate in partenza e fanno più che scrivere file nella tua home:

- **modifiche fuori dalla cartella home,** come la schermata di accesso, che il sistema conferma ogni volta con la tua password;
- **installazione di software** tramite il gestore di pacchetti della distribuzione o Flatpak, anche in questo caso con la conferma del sistema.

## Le tue responsabilità

Usando LinuxRicer accetti di:

- leggere la revisione prima di applicare e tenere un backup tuo di ciò che non puoi permetterti di perdere, soprattutto prima di consentire modifiche fuori dalla cartella home;
- modificare solo computer e account che hai il permesso di modificare; su un computer che appartiene ad altri, come il tuo datore di lavoro o la tua scuola, rispettare le loro regole;
- se condividi un rice, un tema o uno sfondo creato con LinuxRicer, rispettare le licenze dei temi e dei font che contiene (vedi [Componenti di terzi](#componenti-di-terzi));
- rispettare la legge che ti si applica.

## Garanzia e responsabilità

Come stabiliscono le sezioni 15 e 16 della GPL, LinuxRicer è fornito **"così com'è", senza garanzia di alcun tipo**, nei limiti consentiti dalla legge applicabile. L'autore non garantisce che sia privo di errori, che sia adatto a uno scopo particolare o che funzioni con ogni distribuzione, desktop o versione dei programmi.

Nei limiti consentiti dalla legge, l'autore non risponde dei danni derivanti dall'uso di LinuxRicer o dall'impossibilità di usarlo, comprese impostazioni perse o modificate, un desktop che non si avvia come previsto, o problemi causati da software installato tramite il gestore di pacchetti.

Nulla in queste condizioni esclude o limita una responsabilità che per legge non può essere esclusa o limitata. In particolare, l'autore resta responsabile per dolo e colpa grave (art. 1229 del Codice civile). Se sei un consumatore, restano salvi i diritti che ti riconoscono le norme inderogabili a tutela dei consumatori, compresi quelli relativi a morte o danno alla persona (art. 33 del Codice del consumo).

## Nome e logo

La GPL riguarda il codice. Il nome "LinuxRicer" e il logo di LinuxRicer sono segni distintivi del progetto e non sono concessi in licenza con esso; [TRADEMARKS.md](../../TRADEMARKS.md) spiega cosa puoi farne. Questo non limita alcun diritto che la GPL ti riconosce sul codice.

## Componenti di terzi

LinuxRicer include temi, port di schemi di colori e un font realizzati da altri, ciascuno con la propria licenza. Sono elencati, con i testi delle licenze, nell'app in **Settings, Legal, Open source credits** e in [THIRD_PARTY_LICENSES.md](../../THIRD_PARTY_LICENSES.md). I font e i plugin di tmux che può scaricare, e il software installato dal gestore di pacchetti, hanno le proprie licenze.

## Modifiche

Queste condizioni possono essere aggiornate, per esempio quando LinuxRicer acquisisce una nuova funzione. La versione in vigore è sempre nell'app e nel repository del progetto, con la data in alto; la storia completa è nel repository git. Una nuova versione si applica alle release pubblicate dopo di essa.

## Legge applicabile e foro competente

Queste condizioni sono regolate dalla legge italiana. Se sei un consumatore residente in un altro Paese, conservi la tutela delle norme inderogabili del Paese in cui risiedi (art. 6 del Regolamento (UE) 593/2008).

Se sei un consumatore, per le controversie è competente il giudice del luogo in cui risiedi o sei domiciliato (art. 66-bis del Codice del consumo, D.Lgs. 206/2005, e Regolamento (UE) 1215/2012). Negli altri casi è competente il giudice italiano.

In caso di differenze tra la versione italiana e quella inglese, prevale la versione italiana.

## Contatti

Domande su queste condizioni: [roundish-old-comic@duck.com](mailto:roundish-old-comic@duck.com), oppure la pagina GitHub del progetto, https://github.com/HexRelic/LinuxRicer. Vedi le [note legali](LEGAL-NOTICE.it.md).
