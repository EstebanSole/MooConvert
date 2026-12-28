"""Todos los textos de MooConvert. Para anadir un idioma: una entrada en IDIOMAS y su columna en cada texto."""
import locale

IDIOMAS = {'es': 'Español', 'en': 'English', 'pt': 'Português', 'fr': 'Français', 'de': 'Deutsch'}
_orden, _idioma = list(IDIOMAS), 'es'

T = {
    # ventana
    'suelta': ('Suelta aquí tus coches', 'Drop your cars here', 'Solte aqui seus carros', 'Déposez vos voitures ici', 'Autos hier ablegen'),
    'suelta_sub': ('Un coche o un pack entero, tal como viene para FiveM.', 'A single car or a whole pack, just as it comes for FiveM.', 'Um carro ou um pack inteiro, como vem para o FiveM.', 'Une voiture ou un pack entier, tel quel pour FiveM.', 'Ein Auto oder ein ganzes Paket, so wie es für FiveM kommt.'),
    'carpeta': ('Elegir carpeta', 'Choose folder', 'Escolher pasta', 'Choisir un dossier', 'Ordner wählen'),
    'archivo': ('Elegir ZIP, RAR, 7z o RPF', 'Choose ZIP, RAR, 7z or RPF', 'Escolher ZIP, RAR, 7z ou RPF', 'Choisir ZIP, RAR, 7z ou RPF', 'ZIP, RAR, 7z oder RPF wählen'),
    'anadir': ('Añadir', 'Add', 'Adicionar', 'Ajouter', 'Hinzufügen'),
    'ajustes': ('Ajustes', 'Settings', 'Configurações', 'Réglages', 'Einstellungen'),
    'volver': ('Volver', 'Back', 'Voltar', 'Retour', 'Zurück'),
    'un_coche': ('1 coche', '1 car', '1 carro', '1 voiture', '1 Auto'),
    'coches': ('{n} coches', '{n} cars', '{n} carros', '{n} voitures', '{n} Autos'),
    'piezas': ('{n} piezas', '{n} parts', '{n} peças', '{n} pièces', '{n} Teile'),
    'una_pieza': ('1 pieza', '1 part', '1 peça', '1 pièce', '1 Teil'),
    'piezas_sub': ('Son sus piezas de tuning. No cuentan como coches y no pasan al juego.', 'These are its tuning parts. They do not count as cars and are not carried over to the game.', 'São as peças de tuning. Não contam como carros e não passam para o jogo.', "Ce sont ses pièces de tuning. Elles ne comptent pas comme voitures et ne passent pas dans le jeu.", 'Das sind die Tuningteile. Sie zählen nicht als Autos und werden nicht ins Spiel übernommen.'),
    'piezas_metidas': ('Piezas guardadas con su coche: {n}.', 'Parts kept with their car: {n}.', 'Peças guardadas com o carro: {n}.', 'Pièces rangées avec leur voiture : {n}.', 'Teile beim Auto abgelegt: {n}.'),
    'conduccion': ('Conducción', 'Handling', 'Condução', 'Conduite', 'Fahrverhalten'),
    'llantas': ('Llantas', 'Wheels', 'Rodas', 'Jantes', 'Felgen'),
    'auto': ('Automática', 'Automatic', 'Automática', 'Automatique', 'Automatisch'),
    'del_juego': ('Del juego', 'From the game', 'Do jogo', 'Du jeu', 'Aus dem Spiel'),
    'suyas': ('Las suyas', 'Its own', 'As do carro', "D'origine", 'Eigene'),
    'quitar': ('Quitar', 'Remove', 'Remover', 'Retirer', 'Entfernen'),
    'cambiar': ('Cambiar', 'Change', 'Alterar', 'Modifier', 'Ändern'),
    'convertir': ('Convertir', 'Convert', 'Converter', 'Convertir', 'Konvertieren'),
    'poner': ('Poner en mi servidor', 'Add to my server', 'Colocar no meu servidor', 'Mettre sur mon serveur', 'Auf meinen Server'),
    'abrir': ('Abrir resultado', 'Open result', 'Abrir resultado', 'Ouvrir le résultat', 'Ergebnis öffnen'),
    'reintentar': ('Reintentar fallidos', 'Retry failed', 'Tentar de novo os que falharam', 'Réessayer les échecs', 'Fehlgeschlagene wiederholen'),
    'copiar': ('Copiar informe', 'Copy report', 'Copiar relatório', 'Copier le rapport', 'Bericht kopieren'),
    # estados
    'pendiente': ('Sin convertir', 'Not converted', 'Não convertido', 'À convertir', 'Nicht konvertiert'),
    'convirtiendo': ('Convirtiendo', 'Converting', 'Convertendo', 'Conversion', 'Wird konvertiert'),
    'convertido': ('Convertido', 'Converted', 'Convertido', 'Convertie', 'Konvertiert'),
    'listo': ('Listo', 'Ready', 'Pronto', 'Prête', 'Fertig'),
    'fuera': ('No cabe', 'No room', 'Não cabe', 'Pas de place', 'Kein Platz'),
    'error': ('Error', 'Error', 'Erro', 'Erreur', 'Fehler'),
    # avisos de abajo
    'leyendo': ('Leyendo…', 'Reading…', 'Lendo…', 'Lecture…', 'Wird gelesen…'),
    'metidos': ('Añadidos: {n}.', 'Added: {n}.', 'Adicionados: {n}.', 'Ajoutées : {n}.', 'Hinzugefügt: {n}.'),
    'estaban': ('Ya los tenías: {d}. Para cambiarlos, quítalos antes.', 'Already here: {d}. Remove them first to replace them.', 'Já estavam aqui: {d}. Remova-os antes para trocar.', "Déjà présentes : {d}. Retirez-les d'abord pour les remplacer.", 'Schon vorhanden: {d}. Zum Ersetzen zuerst entfernen.'),
    'avance': ('{n} de {t}. Cada coche nuevo tarda alrededor de medio minuto.', '{n} of {t}. Each new car takes about half a minute.', '{n} de {t}. Cada carro novo leva cerca de meio minuto.', '{n} sur {t}. Chaque nouvelle voiture prend environ trente secondes.', '{n} von {t}. Jedes neue Auto dauert etwa eine halbe Minute.'),
    'hecho': ('Listos: {n}. En total, {mb} MB.', 'Ready: {n}. {mb} MB in total.', 'Prontos: {n}. No total, {mb} MB.', 'Prêtes : {n}. {mb} Mo au total.', 'Fertig: {n}. Insgesamt {mb} MB.'),
    'puestos': ('Ya están en tu servidor. Con VI:MP 0.3.9 falta un paso: está en Ajustes.', 'They are on your server. VI:MP 0.3.9 needs one more step: see Settings.', 'Já estão no seu servidor. Com o VI:MP 0.3.9 falta um passo: veja Configurações.', 'Elles sont sur votre serveur. Avec VI:MP 0.3.9, il reste une étape : voir Réglages.', 'Sie sind auf deinem Server. Für VI:MP 0.3.9 fehlt noch ein Schritt: siehe Einstellungen.'),
    'quitados': ('Quitados de tu servidor.', 'Removed from your server.', 'Removidos do seu servidor.', 'Retirées de votre serveur.', 'Von deinem Server entfernt.'),
    'arreglado': ('Hecho. Ya puedes entrar y sacar un coche.', 'Done. You can join and spawn a car now.', 'Feito. Já pode entrar e gerar um carro.', "C'est fait. Vous pouvez rejoindre et faire apparaître une voiture.", 'Erledigt. Du kannst jetzt beitreten und ein Auto spawnen.'),
    'guardada': ('Carpeta guardada.', 'Folder saved.', 'Pasta salva.', 'Dossier enregistré.', 'Ordner gespeichert.'),
    'copiado': ('Informe copiado. Ya puedes pegarlo.', 'Report copied. You can paste it now.', 'Relatório copiado. Já pode colar.', 'Rapport copié. Vous pouvez le coller.', 'Bericht kopiert. Du kannst ihn jetzt einfügen.'),
    'f_datos': ('Leyendo los datos del juego…', 'Reading game data…', 'Lendo os dados do jogo…', 'Lecture des données du jeu…', 'Spieldaten werden gelesen…'),
    'f_montando': ('Montando el recurso…', 'Building the resource…', 'Montando o recurso…', 'Création de la ressource…', 'Ressource wird erstellt…'),
    # ajustes
    's_juego': ('GTA VI', 'GTA VI', 'GTA VI', 'GTA VI', 'GTA VI'),
    's_juego_sub': ('La carpeta de tu juego, versión 1.0.2.1.', 'Your game folder, version 1.0.2.1.', 'A pasta do seu jogo, versão 1.0.2.1.', 'Le dossier de votre jeu, version 1.0.2.1.', 'Dein Spielordner, Version 1.0.2.1.'),
    's_servidor': ('Servidor de VI:MP', 'VI:MP server', 'Servidor VI:MP', 'Serveur VI:MP', 'VI:MP-Server'),
    's_servidor_sub': ('La carpeta donde están server.cfg y resources.', 'The folder with server.cfg and resources.', 'A pasta com server.cfg e resources.', 'Le dossier contenant server.cfg et resources.', 'Der Ordner mit server.cfg und resources.'),
    's_ver': ('Verlos con VI:MP 0.3.9', 'See them on VI:MP 0.3.9', 'Vê-los no VI:MP 0.3.9', 'Les voir avec VI:MP 0.3.9', 'Mit VI:MP 0.3.9 anzeigen'),
    's_ver_sub': ('Esa versión no carga los coches nuevos. Entra una vez a tu servidor, sal, cierra el juego y pulsa aquí. Solo sirve para tu PC, y hay que repetirlo cuando cambien los coches.', 'That version does not load new cars. Join your server once, leave, close the game and press here. It only works for your PC, and must be repeated whenever the cars change.', 'Essa versão não carrega carros novos. Entre uma vez no seu servidor, saia, feche o jogo e clique aqui. Só vale para o seu PC e deve ser repetido quando os carros mudarem.', "Cette version ne charge pas les nouvelles voitures. Rejoignez une fois votre serveur, quittez, fermez le jeu et cliquez ici. Cela ne vaut que pour votre PC et doit être refait à chaque changement.", 'Diese Version lädt neue Autos nicht. Tritt deinem Server einmal bei, verlasse ihn, schließe das Spiel und klicke hier. Das gilt nur für deinen PC und muss nach jeder Änderung wiederholt werden.'),
    's_preparar': ('Preparar mi PC', 'Prepare my PC', 'Preparar meu PC', 'Préparer mon PC', 'Meinen PC vorbereiten'),
    's_quitar': ('Quitar del servidor', 'Remove from server', 'Remover do servidor', 'Retirer du serveur', 'Vom Server entfernen'),
    's_quitar_sub': ('Saca de tu servidor los coches de MooConvert. Aquí los sigues teniendo.', 'Takes the MooConvert cars off your server. You keep them here.', 'Tira do seu servidor os carros do MooConvert. Eles continuam aqui.', 'Retire de votre serveur les voitures de MooConvert. Elles restent ici.', 'Entfernt die MooConvert-Autos von deinem Server. Hier bleiben sie erhalten.'),
    's_informe': ('Informe de errores', 'Error report', 'Relatório de erros', "Rapport d'erreurs", 'Fehlerbericht'),
    's_informe_sub': ('Copia los últimos fallos para pegarlos en un aviso. Lleva los nombres de los coches y sus archivos.', 'Copies the latest errors so you can paste them in a bug report. It includes the names of the cars and their files.', 'Copia os últimos erros para colar em um aviso. Inclui os nomes dos carros e dos arquivos.', 'Copie les dernières erreurs pour les coller dans un signalement. Il contient les noms des voitures et de leurs fichiers.', 'Kopiert die letzten Fehler zum Einfügen in eine Meldung. Enthält die Namen der Autos und ihrer Dateien.'),
    's_idioma': ('Idioma', 'Language', 'Idioma', 'Langue', 'Sprache'),
    'sin_elegir': ('Sin elegir', 'Not chosen', 'Não escolhida', 'Non choisi', 'Nicht gewählt'),
    'creditos': ('Convierte con Vehicle Workshop, de Joe Jungmann. Los coches son de sus autores.', 'Conversion by Vehicle Workshop, by Joe Jungmann. Cars belong to their authors.', 'Conversão pelo Vehicle Workshop, de Joe Jungmann. Os carros são de seus autores.', 'Conversion par Vehicle Workshop, de Joe Jungmann. Les voitures appartiennent à leurs auteurs.', 'Konvertierung mit Vehicle Workshop von Joe Jungmann. Die Autos gehören ihren Autoren.'),
    # ver el coche y aligerar sus texturas
    'ver': ('Ver y optimizar', 'View and optimize', 'Ver e otimizar', 'Voir et optimiser', 'Ansehen und optimieren'),
    'ver_sub': ('Mantén pulsado sobre la imagen para verla a tamaño real.', 'Hold the mouse button on the picture to see it at full size.', 'Mantenha pressionado sobre a imagem para vê-la em tamanho real.', "Maintenez le clic sur l'image pour la voir en taille réelle.", 'Halte die Maustaste auf dem Bild gedrückt, um es in voller Größe zu sehen.'),
    'v_quarter': ('Tres cuartos', 'Three-quarter', 'Três quartos', 'Trois quarts', 'Schräg'),
    'v_side': ('Lado', 'Side', 'Lado', 'Côté', 'Seite'),
    'v_rear': ('Detrás', 'Rear', 'Traseira', 'Arrière', 'Hinten'),
    'v_front': ('Delante', 'Front', 'Frente', 'Avant', 'Vorne'),
    'v_texturas': ('Texturas: antes y después', 'Textures: before and after', 'Texturas: antes e depois', 'Textures : avant et après', 'Texturen: vorher und nachher'),
    'antes_despues': ('{n} ({i} de {t}).  Antes: {a}.  Después: {b}.', '{n} ({i} of {t}).  Before: {a}.  After: {b}.', '{n} ({i} de {t}).  Antes: {a}.  Depois: {b}.', '{n} ({i} sur {t}).  Avant : {a}.  Après : {b}.', '{n} ({i} von {t}).  Vorher: {a}.  Nachher: {b}.'),
    'sin_texturas': ('No tiene texturas propias: no hay nada que aligerar.', 'It has no textures of its own: there is nothing to make lighter.', 'Não tem texturas próprias: não há nada para reduzir.', "Elle n'a pas de textures propres : rien à alléger.", 'Es hat keine eigenen Texturen: Es gibt nichts zu verkleinern.'),
    'optimizar': ('Aligerar texturas', 'Lighter textures', 'Texturas mais leves', 'Alléger les textures', 'Texturen verkleinern'),
    'sin_tocar': ('Original', 'Original', 'Original', 'Original', 'Original'),
    'dibujando': ('Dibujando el coche. Tarda unos segundos…', 'Drawing the car. It takes a few seconds…', 'Desenhando o carro. Leva alguns segundos…', 'Dessin de la voiture. Quelques secondes…', 'Das Auto wird gezeichnet. Das dauert ein paar Sekunden…'),
    'texturas_ahora': ('Sus texturas pesan unos {a} MB.', 'Its textures take about {a} MB.', 'As texturas pesam cerca de {a} MB.', 'Ses textures pèsent environ {a} Mo.', 'Die Texturen belegen etwa {a} MB.'),
    'texturas_pesan': ('Sus texturas pasan de unos {a} MB a {b} MB (−{p} %). El coche entero baja algo menos.', 'Its textures go from about {a} MB to {b} MB (−{p} %). The whole car shrinks a little less.', 'As texturas passam de cerca de {a} MB para {b} MB (−{p} %). O carro inteiro diminui um pouco menos.', "Ses textures passent d'environ {a} Mo à {b} Mo (−{p} %). La voiture entière diminue un peu moins.", 'Die Texturen schrumpfen von etwa {a} MB auf {b} MB (−{p} %). Das ganze Auto schrumpft etwas weniger.'),
    'usar_este': ('Usar en este coche', 'Use for this car', 'Usar neste carro', 'Utiliser pour cette voiture', 'Für dieses Auto verwenden'),
    'usar_todos': ('Usar en todos', 'Use for all', 'Usar em todos', 'Utiliser pour toutes', 'Für alle verwenden'),
    'e_vista': ('No se ha podido dibujar este coche.', 'This car could not be drawn.', 'Não foi possível desenhar este carro.', "Cette voiture n'a pas pu être dessinée.", 'Dieses Auto konnte nicht gezeichnet werden.'),
    # versiones nuevas
    'nueva': ('Hay una versión nueva: {v}', 'New version available: {v}', 'Nova versão disponível: {v}', 'Nouvelle version disponible : {v}', 'Neue Version verfügbar: {v}'),
    's_version': ('Avisar de versiones nuevas', 'Tell me about new versions', 'Avisar sobre novas versões', 'Signaler les nouvelles versions', 'Neue Versionen melden'),
    's_version_sub': ('Al abrirse, pregunta a GitHub cuál es la última. No descarga nada ni envía nada de tus coches.', 'On start, it asks GitHub for the latest one. It downloads nothing and sends nothing about your cars.', 'Ao abrir, pergunta ao GitHub qual é a última. Não baixa nada nem envia nada dos seus carros.', "Au démarrage, demande à GitHub quelle est la dernière. Ne télécharge rien et n'envoie rien sur vos voitures.", 'Fragt beim Start GitHub nach der neuesten. Es wird nichts heruntergeladen und nichts über deine Autos gesendet.'),
    'activar': ('Activar', 'Turn on', 'Ativar', 'Activer', 'Einschalten'),
    'desactivar': ('Desactivar', 'Turn off', 'Desativar', 'Désactiver', 'Ausschalten'),
    # elegir conduccion y preguntas
    'elige_base': ('Se conduce como…', 'Drives like…', 'Dirige como…', 'Se conduit comme…', 'Fährt sich wie…'),
    'elige_base_sub': ('VI:MP no reparte la conducción original. Elige un coche de GTA VI parecido.', 'VI:MP cannot share the original handling. Choose a similar GTA VI car.', 'O VI:MP não distribui a condução original. Escolha um carro parecido do GTA VI.', "VI:MP ne partage pas la conduite d'origine. Choisissez une voiture de GTA VI semblable.", 'VI:MP kann das Original-Fahrverhalten nicht verteilen. Wähle ein ähnliches Auto aus GTA VI.'),
    'elegir': ('Elegir coches', 'Choose cars', 'Escolher carros', 'Choisir les voitures', 'Autos auswählen'),
    'elige_coches': ('El juego admite {n} coches. Elige cuáles entran.', 'The game allows {n} cars. Choose which ones go in.', 'O jogo aceita {n} carros. Escolha quais entram.', 'Le jeu accepte {n} voitures. Choisissez lesquelles garder.', 'Das Spiel erlaubt {n} Autos. Wähle aus, welche dabei sind.'),
    'elegidos': ('Elegidos: {n} de {t}', 'Chosen: {n} of {t}', 'Escolhidos: {n} de {t}', 'Choisies : {n} sur {t}', 'Ausgewählt: {n} von {t}'),
    'buscar': ('Buscar', 'Search', 'Buscar', 'Rechercher', 'Suchen'),
    'trabajando': ('Está trabajando. ¿Cerrar igualmente?', 'Still working. Close anyway?', 'Ainda está trabalhando. Fechar mesmo assim?', 'Un travail est en cours. Fermer quand même ?', 'Es läuft noch etwas. Trotzdem schließen?'),
    'ya_abierto': ('MooConvert ya está abierto.', 'MooConvert is already open.', 'O MooConvert já está aberto.', 'MooConvert est déjà ouvert.', 'MooConvert ist bereits geöffnet.'),
    'cerrar': ('Cerrar', 'Close', 'Fechar', 'Fermer', 'Schließen'),
    'cancelar': ('Cancelar', 'Cancel', 'Cancelar', 'Annuler', 'Abbrechen'),
    'entendido': ('Entendido', 'Got it', 'Entendi', 'Compris', 'Verstanden'),
    'no_entraron': ('Estos no han entrado', 'These could not be added', 'Estes não entraram', "Celles-ci n'ont pas pu être ajoutées", 'Diese konnten nicht hinzugefügt werden'),
    # fallos
    'e_cifrado': ('Viene cifrado por su autor (FiveM Escrow) y no se puede convertir.', 'Encrypted by its author (FiveM Escrow), so it cannot be converted.', 'Está criptografado pelo autor (FiveM Escrow) e não pode ser convertido.', 'Chiffrée par son auteur (FiveM Escrow), elle ne peut pas être convertie.', 'Vom Autor verschlüsselt (FiveM Escrow), daher nicht konvertierbar.'),
    'e_nada': ('Aquí no hay ningún coche de GTA V.', 'There is no GTA V car here.', 'Não há nenhum carro do GTA V aqui.', "Il n'y a aucune voiture de GTA V ici.", 'Hier ist kein Auto aus GTA V.'),
    'e_mapa': ('Es un mapa, no un coche.', 'This is a map, not a car.', 'É um mapa, não um carro.', "C'est une carte, pas une voiture.", 'Das ist eine Karte, kein Auto.'),
    'e_rpf': ('El archivo .rpf está cifrado o dañado.', 'The .rpf file is encrypted or damaged.', 'O arquivo .rpf está criptografado ou danificado.', 'Le fichier .rpf est chiffré ou endommagé.', 'Die .rpf-Datei ist verschlüsselt oder beschädigt.'),
    'e_clave': ('El archivo tiene contraseña.', 'The archive has a password.', 'O arquivo tem senha.', "L'archive a un mot de passe.", 'Das Archiv hat ein Passwort.'),
    'e_partes': ('Es un RAR en varias partes. Descomprímelo y elige la carpeta.', 'This is a multi-part RAR. Extract it and choose the folder.', 'É um RAR em várias partes. Extraia e escolha a pasta.', "C'est un RAR en plusieurs parties. Extrayez-le et choisissez le dossier.", 'Das ist ein mehrteiliges RAR. Entpacke es und wähle den Ordner.'),
    'e_grande': ('Pesa demasiado. Divídelo en carpetas más pequeñas.', 'Too large. Split it into smaller folders.', 'É grande demais. Divida em pastas menores.', 'Trop volumineux. Divisez-le en dossiers plus petits.', 'Zu groß. Teile es in kleinere Ordner auf.'),
    'e_repetido': ('El mismo coche está repetido en varias carpetas.', 'The same car appears in several folders.', 'O mesmo carro está repetido em várias pastas.', 'La même voiture apparaît dans plusieurs dossiers.', 'Dasselbe Auto kommt in mehreren Ordnern vor.'),
    'e_dudoso': ('Hay varias texturas distintas con el mismo nombre y no se sabe cuál es la suya. Mete su carpeta por separado.', 'Several different textures share a name, so it is unclear which one it uses. Add its folder on its own.', 'Há várias texturas diferentes com o mesmo nome e não se sabe qual é a dele. Adicione a pasta dele separadamente.', "Plusieurs textures différentes portent le même nom : impossible de savoir laquelle est la sienne. Ajoutez son dossier séparément.", 'Mehrere verschiedene Texturen haben denselben Namen, daher ist unklar, welche dazugehört. Füge den Ordner einzeln hinzu.'),
    'e_nombre': ('El nombre del modelo solo puede llevar letras sin acento, números, _ y -. Cámbialo en sus archivos y en vehicles.meta.', 'The model name can only have unaccented letters, numbers, _ and -. Change it in its files and in vehicles.meta.', 'O nome do modelo só pode ter letras sem acento, números, _ e -. Altere-o nos arquivos e no vehicles.meta.', 'Le nom du modèle ne peut contenir que des lettres sans accent, des chiffres, _ et -. Changez-le dans ses fichiers et dans vehicles.meta.', 'Der Modellname darf nur Buchstaben ohne Akzente, Ziffern, _ und - enthalten. Ändere ihn in den Dateien und in vehicles.meta.'),
    'e_version': ('Tu juego no es la versión 1.0.2.1.', 'Your game is not version 1.0.2.1.', 'Seu jogo não é a versão 1.0.2.1.', "Votre jeu n'est pas en version 1.0.2.1.", 'Dein Spiel ist nicht Version 1.0.2.1.'),
    'e_faltan': ('Le falta el modelo (.yft) o las texturas (.ytd).', 'Its model (.yft) or textures (.ytd) are missing.', 'Falta o modelo (.yft) ou as texturas (.ytd).', 'Il manque le modèle (.yft) ou les textures (.ytd).', 'Modell (.yft) oder Texturen (.ytd) fehlen.'),
    'e_roto': ('El modelo o las texturas están dañados o incompletos.', 'Its model or textures are damaged or incomplete.', 'O modelo ou as texturas estão danificados ou incompletos.', 'Le modèle ou les textures sont endommagés ou incomplets.', 'Modell oder Texturen sind beschädigt oder unvollständig.'),
    'e_motor': ('No se ha podido convertir: {d}', 'Could not convert it: {d}', 'Não foi possível converter: {d}', 'Conversion impossible : {d}', 'Konvertierung fehlgeschlagen: {d}'),
    'e_tarda': ('Ha tardado demasiado y lo he parado.', 'It took too long and was stopped.', 'Demorou demais e foi interrompido.', 'Trop long, la conversion a été arrêtée.', 'Es hat zu lange gedauert und wurde abgebrochen.'),
    'e_ruta': ('No encuentro esa ruta.', 'That path does not exist.', 'Esse caminho não existe.', "Ce chemin n'existe pas.", 'Dieser Pfad existiert nicht.'),
    'e_vacio': ('Todavía no hay ningún coche.', 'There are no cars yet.', 'Ainda não há nenhum carro.', "Il n'y a encore aucune voiture.", 'Es gibt noch keine Autos.'),
    'e_juego': ('No encuentro GTA VI. Elige su carpeta en Ajustes.', 'GTA VI was not found. Choose its folder in Settings.', 'GTA VI não encontrado. Escolha a pasta em Configurações.', 'GTA VI est introuvable. Choisissez son dossier dans Réglages.', 'GTA VI wurde nicht gefunden. Wähle den Ordner in den Einstellungen.'),
    'e_juego_mal': ('Esa no es: dentro tienen que estar packs.rpf, levels.rpf y data.rpf.', 'Wrong folder: it must contain packs.rpf, levels.rpf and data.rpf.', 'Pasta errada: deve conter packs.rpf, levels.rpf e data.rpf.', 'Mauvais dossier : il doit contenir packs.rpf, levels.rpf et data.rpf.', 'Falscher Ordner: packs.rpf, levels.rpf und data.rpf müssen darin sein.'),
    'e_servidor_mal': ('Esa no es: dentro tienen que estar server.cfg y la carpeta resources.', 'Wrong folder: it must contain server.cfg and the resources folder.', 'Pasta errada: deve conter server.cfg e a pasta resources.', 'Mauvais dossier : il doit contenir server.cfg et le dossier resources.', 'Falscher Ordner: server.cfg und der Ordner resources müssen darin sein.'),
    'e_ninguno': ('No se ha podido convertir ninguno. El motivo está debajo de cada coche.', 'None could be converted. The reason is under each car.', 'Nenhum pôde ser convertido. O motivo está abaixo de cada carro.', "Aucune n'a pu être convertie. La raison figure sous chaque voiture.", 'Keines konnte konvertiert werden. Der Grund steht unter jedem Auto.'),
    'e_cerrar': ('Cierra antes VI:MP y su servidor.', 'Close VI:MP and its server first.', 'Feche antes o VI:MP e o servidor.', "Fermez d'abord VI:MP et son serveur.", 'Schließe zuerst VI:MP und den Server.'),
    'e_cerrar_juego': ('Cierra antes el juego y VI:MP.', 'Close the game and VI:MP first.', 'Feche antes o jogo e o VI:MP.', "Fermez d'abord le jeu et VI:MP.", 'Schließe zuerst das Spiel und VI:MP.'),
    'e_servidor': ('No encuentro tu servidor. Elige su carpeta en Ajustes.', 'Your server was not found. Choose its folder in Settings.', 'Servidor não encontrado. Escolha a pasta em Configurações.', 'Serveur introuvable. Choisissez son dossier dans Réglages.', 'Dein Server wurde nicht gefunden. Wähle den Ordner in den Einstellungen.'),
    'e_cfg': ('Tu server.cfg no está en UTF-8 y VI:MP no puede leerlo. Guárdalo como UTF-8 y vuelve a intentarlo.', 'Your server.cfg is not UTF-8, so VI:MP cannot read it. Save it as UTF-8 and try again.', 'Seu server.cfg não está em UTF-8 e o VI:MP não consegue lê-lo. Salve-o como UTF-8 e tente de novo.', "Votre server.cfg n'est pas en UTF-8 et VI:MP ne peut pas le lire. Enregistrez-le en UTF-8 et réessayez.", 'Deine server.cfg ist nicht in UTF-8, daher kann VI:MP sie nicht lesen. Speichere sie als UTF-8 und versuche es erneut.'),
    'e_otra_lista': ('El recurso «{d}» ya trae otra lista de vehículos y solo puede haber una. Quítalo del servidor y añade aquí sus coches.', 'The resource “{d}” already has a vehicle list and only one is allowed. Take it off the server and add its cars here.', 'O recurso “{d}” já tem uma lista de veículos e só pode haver uma. Tire-o do servidor e adicione os carros aqui.', 'La ressource « {d} » contient déjà une liste de véhicules et une seule est possible. Retirez-la du serveur et ajoutez ses voitures ici.', 'Die Ressource „{d}“ hat schon eine Fahrzeugliste, und nur eine ist möglich. Entferne sie vom Server und füge ihre Autos hier hinzu.'),
    'e_ajena': ('La carpeta {d} no la ha hecho MooConvert: no la toco.', 'MooConvert did not create the folder {d}, so it was left alone.', 'A pasta {d} não foi criada pelo MooConvert e não será alterada.', "Le dossier {d} n'a pas été créé par MooConvert : il reste intact.", 'Der Ordner {d} stammt nicht von MooConvert und bleibt unverändert.'),
    'e_convierte_antes': ('Convierte antes los coches.', 'Convert the cars first.', 'Converta os carros antes.', "Convertissez d'abord les voitures.", 'Konvertiere zuerst die Autos.'),
    'e_pon_antes': ('Pon antes los coches en tu servidor.', 'Add the cars to your server first.', 'Coloque antes os carros no servidor.', "Mettez d'abord les voitures sur votre serveur.", 'Bringe die Autos zuerst auf deinen Server.'),
    'e_sin_descargar': ('Tu juego aún no ha descargado estos coches. Entra una vez a tu servidor, sal, cierra el juego y vuelve a intentarlo.', 'Your game has not downloaded these cars yet. Join your server once, leave, close the game and try again.', 'Seu jogo ainda não baixou estes carros. Entre uma vez no servidor, saia, feche o jogo e tente de novo.', "Votre jeu n'a pas encore téléchargé ces voitures. Rejoignez une fois votre serveur, quittez, fermez le jeu et réessayez.", 'Dein Spiel hat diese Autos noch nicht geladen. Tritt deinem Server einmal bei, verlasse ihn, schließe das Spiel und versuche es erneut.'),
    'e_cabe': ('El juego admite {n} coches añadidos como mucho.', 'The game allows {n} added cars at most.', 'O jogo aceita no máximo {n} carros adicionados.', 'Le jeu accepte {n} voitures ajoutées au maximum.', 'Das Spiel erlaubt höchstens {n} zusätzliche Autos.'),
    'e_raro': ('Algo ha fallado: {d}', 'Something went wrong: {d}', 'Algo deu errado: {d}', "Une erreur s'est produite : {d}", 'Etwas ist schiefgelaufen: {d}'),
    'e_total': ('Con estos coches tu servidor repartiría {gb} GB. VI:MP admite {m} GB y nadie podría entrar. Quita coches u otros recursos.', 'With these cars your server would stream {gb} GB. VI:MP allows {m} GB, so nobody could join. Remove cars or other resources.', 'Com estes carros seu servidor distribuiria {gb} GB. O VI:MP aceita {m} GB e ninguém poderia entrar. Remova carros ou outros recursos.', 'Avec ces voitures, votre serveur distribuerait {gb} Go. VI:MP en accepte {m} et personne ne pourrait entrer. Retirez des voitures ou des ressources.', 'Mit diesen Autos würde dein Server {gb} GB verteilen. VI:MP erlaubt {m} GB, also könnte niemand beitreten. Entferne Autos oder andere Ressourcen.'),
    'a_archivo': ('{d} es demasiado grande para VI:MP.', '{d} is too large for VI:MP.', '{d} é grande demais para o VI:MP.', '{d} est trop volumineux pour VI:MP.', '{d} ist zu groß für VI:MP.'),
    'a_total': ('Pesan demasiado para VI:MP. Quita coches o usa las llantas del juego.', 'Too large for VI:MP. Remove cars or use the game wheels.', 'É pesado demais para o VI:MP. Remova carros ou use as rodas do jogo.', 'Trop lourd pour VI:MP. Retirez des voitures ou utilisez les jantes du jeu.', 'Zu groß für VI:MP. Entferne Autos oder nutze die Felgen aus dem Spiel.'),
}


def pon_idioma(codigo):
    global _idioma
    if codigo not in IDIOMAS:       # el de Windows, y si no esta, ingles
        codigo = (locale.getlocale()[0] or '').lower()
        nombres = {'spanish': 'es', 'english': 'en', 'portuguese': 'pt', 'french': 'fr', 'german': 'de'}
        codigo = next((c for n, c in nombres.items() if codigo.startswith(n)), codigo[:2])
    _idioma = codigo if codigo in IDIOMAS else 'en'
    return _idioma


def t(clave, **datos):
    fila = T[clave]
    return fila[_orden.index(_idioma)].format(**datos)
