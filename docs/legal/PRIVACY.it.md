# Informativa sulla privacy

Come LinuxRicer tratta i dati personali, ai sensi del Regolamento generale sulla protezione dei dati (GDPR, Regolamento (UE) 2016/679) e del Codice in materia di protezione dei dati personali (D.Lgs. 196/2003).
In breve: l'app non invia nulla su di te e l'autore non riceve alcun dato tramite essa. [English version](PRIVACY.md).

- 🟢 [In breve](#in-breve)
- 🧑 [Titolare del trattamento](#titolare-del-trattamento)
- 💻 [Cosa fa l'app sul computer](#cosa-fa-lapp-sul-computer)
- 🌐 [Le poche cose che vanno in rete](#le-poche-cose-che-vanno-in-rete)
- 💬 [Quando contatti l'autore](#quando-contatti-lautore)
- 📦 [Download e repository dei pacchetti](#download-e-repository-dei-pacchetti)
- ⚖️ [I tuoi diritti](#i-tuoi-diritti)
- 🧒 [Minori](#minori)
- 🔄 [Modifiche all'informativa](#modifiche-allinformativa)

Ultimo aggiornamento: 26 dicembre 2026, per LinuxRicer 1.11.2.

## In breve

- LinuxRicer non contiene strumenti di analisi, pubblicità, tracciamento, servizi di segnalazione dei crash né controlli degli aggiornamenti. Non invia mai nulla su di te o sul tuo computer all'autore né ad altri.
- Non ci sono account né cookie.
- Tutto ciò che LinuxRicer legge (il tuo desktop, i tuoi file di configurazione, i tuoi sfondi) è trattato sul tuo computer, sotto il tuo controllo, e resta lì.
- L'app va in rete solo per ciò che scegli tu: i font liberi di un rice che selezioni (attivo in partenza; puoi disattivarlo o fartelo chiedere prima), due plugin di tmux e il software del tuo gestore di pacchetti (entrambi disattivati in partenza).
- L'autore riceve dati personali solo se scegli di contattarlo, per esempio aprendo una segnalazione su GitHub.

## Titolare del trattamento

LinuxRicer è software libero scritto e mantenuto da **HexRelic**, persona fisica che pubblica il progetto con questo nome. Per i dati descritti in [Quando contatti l'autore](#quando-contatti-lautore), il titolare del trattamento è HexRelic.

Contatto per le richieste sulla privacy e per tutto ciò che è riservato: [roundish-old-comic@duck.com](mailto:roundish-old-comic@duck.com). Puoi anche usare la pagina GitHub del progetto, https://github.com/HexRelic/LinuxRicer, dove il modulo privato in **Security**, **Report a vulnerability** è letto solo dal manutentore.

Non c'è un responsabile della protezione dei dati: non è richiesto per un progetto che non tratta dati personali su larga scala (art. 37 GDPR).

## Cosa fa l'app sul computer

Quando usi LinuxRicer, i dati restano sul tuo computer e sono gestiti dall'app per te. L'autore non vi ha accesso e nulla viene trasmesso.

- **Riconoscimento del sistema.** LinuxRicer legge quale distribuzione, desktop, sessione e gestore di pacchetti usi, e quali programmi supportati, font, temi, app Flatpak ed estensioni di GNOME sono installati. Queste informazioni sono mostrate a schermo e servono a capire cosa può personalizzare.
- **I tuoi file di configurazione.** Legge i file di configurazione dei programmi che scegli di personalizzare, per mostrarti cosa cambierebbe, e scrive i propri file e impostazioni per quei programmi dentro la tua cartella home. Scrive fuori dalla home (per esempio la schermata di accesso) solo se lo consenti nelle impostazioni, e ogni volta il sistema ti chiede la password.
- **Sfondi e palette.** Le immagini che scegli vengono lette per mostrarle e per estrarne i colori. Gli sfondi generati da LinuxRicer sono salvati nella sua cartella dati. Se personalizzi la schermata di accesso, il menu di avvio o la schermata di caricamento, una copia del tuo sfondo finisce fuori dalla tua home, dove ogni account di questo computer può vederla; per la schermata di accesso puoi scegliere invece un colore uniforme, e Annulla rimuove la copia.
- **Backup e istantanee.** Prima di modificare un file, LinuxRicer ne copia il vecchio contenuto in un backup, così Annulla può rimetterlo a posto. All'apertura può anche salvare un'istantanea di tutti i file e le impostazioni che gestisce. Queste copie possono contenere ciò che c'era nei tuoi file di configurazione, come nomi di cartelle, il tuo nome utente o una chiave che tieni in un file di impostazioni. Restano nella tua home, leggibili solo da te. Per impostazione predefinita LinuxRicer conserva gli ultimi 40 backup e le ultime 10 istantanee di sessione (puoi cambiare entrambi i valori nelle impostazioni), più l'istantanea della configurazione originale, e cancella quelli più vecchi. Puoi cancellarli tu stesso dalla pagina History.
- **Controllo di ciò che è stato applicato.** LinuxRicer conserva in `~/.local/state/linuxricer` un elenco dei file e delle impostazioni che ha applicato, con un'impronta (checksum) di ogni file e il rice da cui proviene. Qualche secondo dopo ogni applicazione, e a ogni apertura, confronta l'elenco con il tuo desktop, per dirti che cosa hanno cambiato altri programmi. Puoi disattivare il controllo all'apertura nelle impostazioni. L'elenco resta sul tuo computer, leggibile solo da te.
- **App Flatpak.** Se *All other Flatpak apps* è attivo, come lo è in partenza, applicando un rice ogni app Flatpak del computer può leggere tre posti che prima non vedeva: `~/.config/gtk-4.0`, le cartelle dei temi e `~/.config/kdeglobals`. Contengono colori, font e file dei temi. Le app non possono modificarli, e `~/.config/gtk-3.0`, dove il gestore di file tiene i segnalibri, non viene aperta. Lo vedi prima di applicare, e Annulla lo revoca.
- **Posizione per chiaro e scuro.** Se attivi il passaggio automatico all'alba e al tramonto, inserisci una latitudine e una longitudine. Sono salvate nelle impostazioni di LinuxRicer e usate solo per calcolare alba e tramonto sul tuo computer. Non viene usato alcun servizio di localizzazione. Il passaggio è eseguito da un timer utente di systemd, che puoi disattivare in qualsiasi momento.
- **Anteprime.** Le anteprime del prompt, della barra di tmux e delle finestre GTK sono disegnate da processi ausiliari di breve durata, che usano una cartella home usa e getta e non possono modificare il tuo vero desktop.
- **Impostazioni, rice e registro.** Le preferenze, i tuoi rice e i file esportati sono salvati in `~/.config/linuxricer` e `~/.local/share/linuxricer`. Un registro locale in `~/.local/state/linuxricer` annota cosa ha fatto l'app, compresi i percorsi dei file; è limitato a circa 1 MB e puoi vederlo, svuotarlo o disattivarlo nelle impostazioni. Non viene mai inviato.
- **Rice esportati.** Un rice esportato contiene nome, palette, font e opzioni, senza il percorso dello sfondo. Se lo condividi, decidi tu con chi.

Disinstallare LinuxRicer lascia le sue cartelle nella tua home, così puoi ancora annullare le modifiche; per rimuovere tutto cancella `~/.config/linuxricer`, `~/.local/share/linuxricer`, `~/.local/state/linuxricer` e `~/.cache/linuxricer`. L'autore non ne ha mai una copia.

## Le poche cose che vanno in rete

LinuxRicer si collega a internet solo in questi casi, ciascuno conseguenza di una tua scelta:

- **I font di un rice.** Quando scegli un rice che usa un font che non hai, LinuxRicer lo scarica da GitHub (`raw.githubusercontent.com`) se è libero, oppure scarica un font libero che gli somiglia se non lo è. Può chiedere solo i file di un elenco fisso incluso nell'app, e controlla ciascun file prima di usarlo. La funzione è attiva in partenza, perché senza i suoi font il rice non avrebbe l'aspetto mostrato, e l'app te lo dice la prima volta. In **Settings**, **Software and fonts**, puoi farti chiedere prima, oppure tenere i tuoi font e non scaricarne mai. Come per qualsiasi download, GitHub vede il tuo indirizzo IP e quale file viene richiesto, e li tratta secondo la propria [informativa](https://docs.github.com/site-policy/privacy-policies/github-general-privacy-statement). La richiesta contiene il nome dell'app e nulla su di te o sul tuo computer: nessun cookie, nessun identificativo, nessuna versione dell'app o del sistema.
- **Plugin di tmux.** Se attivi *Install TPM and tmux-autoreload* nella pagina di tmux e applichi, LinuxRicer scarica questi due progetti da GitHub (`github.com` o `codeload.github.com`) a versioni fisse e verificate. Come per qualsiasi download, GitHub vede il tuo indirizzo IP e la richiesta, e li tratta secondo la propria [informativa](https://docs.github.com/site-policy/privacy-policies/github-general-privacy-statement). Con la richiesta non viene inviato nulla su di te. Una volta installato, TPM installa anche gli altri plugin elencati nel tuo `tmux.conf`, da dove sono pubblicati; questo dipende dalla tua configurazione, non da LinuxRicer.
- **Installazione di software.** Per impostazione predefinita LinuxRicer mostra solo il comando di installazione da copiare. Se nelle impostazioni scegli *Install it, with my password* e confermi, esegue il gestore di pacchetti della tua distribuzione o Flatpak, che scaricano dai repository della distribuzione o da Flathub secondo le informative di quei servizi.
- **Link.** Le pagine dei progetti e gli altri link si aprono nel browser solo quando li clicchi.

## Quando contatti l'autore

Se scrivi all'autore via email, oppure apri una segnalazione, scrivi un commento, invii una pull request o una segnalazione privata su GitHub, l'autore riceve ciò che scegli di inviare: il tuo indirizzo email o il tuo nome utente e profilo GitHub, il testo ed eventuali allegati (per esempio un registro o uno screenshot).

- **Finalità:** risponderti, correggere errori e problemi di sicurezza, conservare la storia dello sviluppo del progetto.
- **Base giuridica:** il legittimo interesse dell'autore a mantenere il progetto e a rispondere a chi lo usa (art. 6, par. 1, lett. f GDPR). Non sei obbligato a fornire nulla; senza queste informazioni l'autore semplicemente non può risponderti.
- **Chi altro li vede:** segnalazioni, commenti e pull request sono pubblici su GitHub. Le segnalazioni private sono visibili solo al manutentore. GitHub, Inc. ospita il progetto e tratta questi dati come titolare autonomo secondo la propria [informativa](https://docs.github.com/site-policy/privacy-policies/github-general-privacy-statement), compresi i trasferimenti al di fuori dello Spazio economico europeo con le garanzie lì descritte. Le email passano dal servizio di inoltro DuckDuckGo Email Protection, che non le conserva, fino alla casella privata dell'autore; i fornitori di posta coinvolti trattano i messaggi solo per recapitarli e conservarli. L'autore non vende né comunica i tuoi dati ad altri.
- **Per quanto tempo:** segnalazioni e pull request pubbliche restano nella storia del progetto finché il progetto esiste. Le email e le segnalazioni private sono cancellate quando non servono più a gestire il problema, al più tardi due anni dopo la chiusura. Puoi chiedere in qualsiasi momento la rimozione dei tuoi dati (vedi [I tuoi diritti](#i-tuoi-diritti)); puoi anche modificare o eliminare da solo i tuoi commenti su GitHub.

Registri e screenshot possono mostrare percorsi di file, il tuo nome utente o i programmi che usi. Controllali prima di allegarli a una segnalazione pubblica.

Non vengono prese decisioni automatizzate né effettuata profilazione.

## Download e repository dei pacchetti

LinuxRicer si scarica da GitHub: dalla pagina Releases del progetto, oppure dal repository apt e pacman di HexRelic, che contiene tutte le app Linux di HexRelic.

Se aggiungi quel repository, il tuo gestore di pacchetti scarica da hexrelic.github.io l'elenco dei pacchetti ogni volta che cerca aggiornamenti, e anche le nuove versioni di LinuxRicer. Quell'indirizzo è GitHub Pages, e GitHub [registra gli indirizzi IP dei visitatori](https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages#data-collection) per motivi di sicurezza. GitHub vede il tuo indirizzo IP, l'ora e cosa è stato scaricato, e decide in autonomia come trattarlo, secondo la propria [informativa](https://docs.github.com/site-policy/privacy-policies/github-general-privacy-statement). Se togli il repository dal sistema, queste connessioni cessano.

L'autore non riceve questi registri e vede solo il numero complessivo di download dalla pagina Releases: mai chi ha scaricato l'app o chi controlla gli aggiornamenti.

## I tuoi diritti

Ai sensi degli articoli da 15 a 22 GDPR puoi chiedere all'autore l'accesso ai tuoi dati personali, la rettifica o la cancellazione, la limitazione del trattamento, la portabilità, e puoi opporti al trattamento basato sul legittimo interesse. Scrivi a [roundish-old-comic@duck.com](mailto:roundish-old-comic@duck.com) (oppure usa i canali indicati in [Titolare del trattamento](#titolare-del-trattamento)). L'autore può chiederti informazioni per verificare la tua identità quando servono a capire quali dati sono tuoi. Riceverai risposta entro un mese, prorogabile di altri due mesi per le richieste complesse (art. 12 GDPR). Le richieste sono gratuite.

Poiché l'app non invia nulla, l'autore non ha dati su come usi LinuxRicer e non può rispondere a domande in merito: quei dati sono solo sul tuo computer.

Hai inoltre il diritto di proporre reclamo a un'autorità di controllo (art. 77 GDPR): in Italia il Garante per la protezione dei dati personali, https://www.garanteprivacy.it, oppure l'autorità del Paese dell'UE in cui vivi o lavori.

## Minori

LinuxRicer non raccoglie dati personali di nessuno, minori compresi. Il contatto con l'autore avviene su GitHub, che prevede una propria età minima.

## Modifiche all'informativa

Se cambia il modo in cui LinuxRicer tratta i dati, questa informativa viene aggiornata prima del rilascio della modifica, con una nuova data in alto e una nota nelle note di rilascio. La storia completa del testo è nel repository git del progetto.

In caso di differenze tra la versione italiana e quella inglese, prevale la versione italiana.
