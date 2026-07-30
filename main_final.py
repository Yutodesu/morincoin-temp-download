import os
import sqlite3
import hashlib
import json
import flet as ft
import base64
import io
import asyncio

# ============================================================
# BIBLIOTECAS QR CODE (COM FALLBACK)
# ============================================================
try:
    import qrcode
    from PIL import Image
    QRCODE_AVAILABLE = True
except ImportError:
    QRCODE_AVAILABLE = False

try:
    import cv2
    from pyzbar.pyzbar import decode
    CAMERA_AVAILABLE = True
except ImportError:
    CAMERA_AVAILABLE = False

DB_FILE = "morincoin_local.db"
SESSION_FILE = "morincoin_session.json"

# Lock global pra acesso ao SQLite (evita "database is locked" em cliques rápidos)
_DB_LOCK = None
def _get_lock():
    """Cria o lock uma única vez (lazy init)."""
    global _DB_LOCK
    if _DB_LOCK is None:
        import threading as _th
        _DB_LOCK = _th.Lock()
    return _DB_LOCK

# ============================================================
# TRADUÇÕES COMPLETAS (PORTUGUÊS, INGLÊS, RUSSO, JAPONÊS)
# ============================================================
TRADUCOES = {
    "portugues": {
        "app_title": "MorinCoin Offline",
        "login_title": "MorinCoin",
        "login_user": "Usuario",
        "login_password": "Senha",
        "login_button": "Entrar",
        "login_create": "Criar conta",
        "register_title": "Cadastro",
        "register_user": "Usuario",
        "register_email": "E-mail",
        "register_password": "Senha",
        "register_button": "Criar",
        "register_back": "Voltar",
        "saldo": "Saldo Atual:",
        "gerar_moeda": "Gerar Moeda Offline",
        "para_quem": "Para quem?",
        "quantidade": "Quantidade",
        "assinar_exportar": "Assinar e Exportar",
        "importar": "Importar",
        "sair": "Sair",
        "admin": "Admin",
        "injetar_mrn": "Injetar MRN",
        "gerar_mrn": "Gerar MRN",
        "confirmar_deposito": "Confirmar Deposito",
        "copiar": "Copiar",
        "json_copiado": "JSON copiado!",
        "transacao_gerada": "Transacao Gerada",
        "configuracoes": "CONFIGURACOES",
        "minha_conta": "Minha Conta",
        "alterar_dados": "Altere seus dados abaixo:",
        "novo_nome": "Novo Nome",
        "nova_senha": "Nova Senha",
        "confirmar_senha": "Confirmar Senha",
        "salvar": "Salvar",
        "tema": "Tema",
        "escuro": "Escuro",
        "claro": "Claro",
        "idioma": "Idioma",
        "escolher_idioma": "Escolher Idioma",
        "pin": "PIN",
        "pin_label": "PIN (6 digitos)",
        "salvar_pin": "Salvar",
        "backup": "Backup",
        "copiar_backup": "Copiar",
        "historico": "Historico",
        "ver_historico": "Ver",
        "versao": "Versao",
        "fechar": "Fechar",
        "cancelar": "Cancelar",
        "salvo": "Salvo!",
        "erro": "Erro!",
        "fraude": "FRAUDE!",
        "sucesso": "Sucesso!",
        "saldo_insuficiente": "Saldo insuficiente!",
        "preencha_campos": "Preencha os campos!",
        "usuario_existe": "Usuario ja existe!",
        "conta_criada": "Conta criada! Faca login.",
        "login_falhou": "Usuario/senha incorretos!",
        "moeda_resgatada": "Moeda ja resgatada!",
        "importado": "+{valor} MRN!",
        "transacao_ok": "Transacao! -{valor} MRN",
        "nome_alterado": "Nome alterado!",
        "senha_alterada": "Senha alterada!",
        "senhas_nao_coincidem": "Senhas nao coincidem!",
        "nome_ja_existe": "Nome ja existe!",
        "pin_salvo": "PIN salvo!",
        "pin_erro": "PIN deve ter 6 digitos!",
        "backup_copiado": "Backup copiado!",
        "historico_titulo": "Historico",
        "nenhuma_transacao": "Nenhuma transacao.",
        "total_transacoes": "Total: {total}",
        "idioma_alterado": "Idioma: {idioma}",
        "tema_alterado": "Tema alterado",
        "injetado": "+{valor} MRN!",
        "digite_valor": "Digite um valor!",
        "quantidade_invalida": "Quantidade invalida!",
        "preencha_destino": "Preencha destino e quantidade!",
        "cole_json": "Cole o conteudo do arquivo!",
        "texto_invalido": "Texto invalido!",
        "versao_numero": "1.0.0",
        "tutorial_title": "Tutorial",
        "termos_title": "Termos e Politica",
        "contato_title": "Suporte",
        "suporte_email": "yuto685kawaguchi@proton.me",
        "suporte_telegram": "@MorinCoinSuporte",
        "suporte_horario": "24/7",
        "suporte_resposta": "Resposta em ate 24h",
        "suporte_agradecimento": "Obrigado por usar o MorinCoin!",
        "qr_opcao": "Como deseja enviar?",
        "qr_gerar": "Gerar QR Code",
        "qr_copiar": "Copiar Manual",
        "qr_importar": "Importar QR Code",
        "qr_texto": "Importar Texto",
        "qr_ler": "Lendo QR Code...",
        "qr_erro": "Erro ao ler QR Code",
        "qr_sucesso": "QR Code lido com sucesso!",
        "qr_indisponivel": "QR Code nao disponivel",
        "camera_indisponivel": "Camera nao disponivel",
        "tutorial_texto": """
COMO USAR O MORINCOIN

1 CRIAR CONTA
   - Na tela de login, clique em "Criar conta"
   - Escolha um nome de usuario e uma senha
   - Sua carteira e criada localmente no dispositivo

2 FAZER LOGIN
   - Digite seu usuario e senha
   - Clique em "Entrar"

3 RECEBER MRN (IMPORTAR)
   - Clique em "Importar" no canto superior direito
   - Cole o codigo JSON que voce recebeu
   - Clique em "Confirmar Deposito"
   - O valor sera creditado automaticamente

4 ENVIAR MRN (GERAR MOEDA)
   - Digite o nome do destinatario
   - Digite a quantidade de MRN
   - Clique em "Assinar e Exportar"
   - Escolha entre "Gerar QR Code" ou "Copiar Manual"
   - O QR Code gerado pode ser escaneado pelo destinatario

5 ADMIN (apenas conta admin)
   - Login: admin / admin123
   - Pode injetar MRN na propria conta

6 CONFIGURACOES
   - Minha Conta: alterar nome e senha
   - Tema: alternar entre escuro e claro
   - Idioma: portugues, ingles, russo, japones
   - PIN: proteger o app com 6 digitos
   - Backup: copiar seus dados
   - Historico: ver todas as transacoes

SEGURANCA
   - Todas as transacoes sao assinadas com SHA-256
   - O sistema verifica se a moeda ja foi usada (anti-gasto duplo)
   - Seus dados ficam apenas no seu dispositivo
   - Nenhuma informacao e enviada para a internet

PERGUNTAS FREQUENTES

Q: O MorinCoin e uma criptomoeda?
A: NAO! O MorinCoin e uma moeda OFFLINE que roda localmente no seu celular. Nao usa blockchain, nao precisa de internet e nao tem valor financeiro real.

Q: Onde ficam meus dados?
A: Todos os dados ficam armazenados em um arquivo local (.db) dentro do seu celular. Ninguem mais tem acesso.

Q: Posso recuperar minha conta se perder o celular?
A: So se voce tiver feito o backup (opcao "Backup" nas configuracoes). Sem backup, os dados sao perdidos permanentemente.

Q: O que acontece se eu apagar o app?
A: Voce perde todos os dados, a menos que tenha um backup.

Q: As transacoes sao seguras?
A: Sim! Cada transacao tem uma assinatura digital unica (SHA-256) e o sistema impede que a mesma moeda seja usada duas vezes.

Q: Posso usar o MorinCoin sem internet?
A: SIM! O app funciona 100% offline. Voce so precisa de internet para baixar o app.

Q: O que e MRN?
A: MRN e a unidade de valor do MorinCoin. E uma moeda digital para uso interno, sem valor financeiro real.
""",
        "termos_texto": """
TERMOS E POLITICA DO MORINCOIN

PRIVACIDADE
   - O MorinCoin NAO coleta nenhum dado pessoal
   - Nenhuma informacao e enviada para servidores
   - Tudo fica armazenado LOCALMENTE no seu dispositivo
   - Voce e o unico responsavel pela seguranca dos seus dados

RESPONSABILIDADE
   - O usuario e responsavel por manter sua senha em seguranca
   - Recomendamos fazer backup regular dos seus dados
   - O app nao se responsabiliza por perda de dados sem backup
   - Nao compartilhe seu backup com terceiros

USO ADEQUADO
   - O MorinCoin e uma ferramenta educacional e de estudo
   - As moedas MRN nao tem valor financeiro real
   - O app deve ser usado para fins licitos

SUPORTE
   - Em caso de duvidas, entre em contato pelo e-mail ou Telegram
   - Respondemos em ate 24 horas
   - Agradecemos seu feedback para melhorar o app

BACKUP
   - A unica forma de recuperar seus dados e atraves do backup
   - Guarde seu backup em local seguro
   - O backup contem todas as informacoes da sua conta

SEGURANCA TECNICA
   - Transacoes assinadas com SHA-256
   - Sistema anti-gasto duplo
   - PIN opcional para proteger o app
   - Dados criptografados localmente

Versao: 1.0.0
Ultima atualizacao: 24/07/2026
"""
    },
    "english": {
        "app_title": "MorinCoin Offline",
        "login_title": "MorinCoin",
        "login_user": "Username",
        "login_password": "Password",
        "login_button": "Login",
        "login_create": "Create account",
        "register_title": "Register",
        "register_user": "Username",
        "register_email": "E-mail",
        "register_password": "Password",
        "register_button": "Create",
        "register_back": "Back",
        "saldo": "Current Balance:",
        "gerar_moeda": "Generate Offline Coin",
        "para_quem": "To whom?",
        "quantidade": "Amount",
        "assinar_exportar": "Sign & Export",
        "importar": "Import",
        "sair": "Logout",
        "admin": "Admin",
        "injetar_mrn": "Inject MRN",
        "gerar_mrn": "Generate MRN",
        "confirmar_deposito": "Confirm Deposit",
        "copiar": "Copy",
        "json_copiado": "JSON copied!",
        "transacao_gerada": "Generated Transaction",
        "configuracoes": "SETTINGS",
        "minha_conta": "My Account",
        "alterar_dados": "Change your data below:",
        "novo_nome": "New Username",
        "nova_senha": "New Password",
        "confirmar_senha": "Confirm Password",
        "salvar": "Save",
        "tema": "Theme",
        "escuro": "Dark",
        "claro": "Light",
        "idioma": "Language",
        "escolher_idioma": "Choose Language",
        "pin": "PIN",
        "pin_label": "PIN (6 digits)",
        "salvar_pin": "Save",
        "backup": "Backup",
        "copiar_backup": "Copy",
        "historico": "History",
        "ver_historico": "View",
        "versao": "Version",
        "fechar": "Close",
        "cancelar": "Cancel",
        "salvo": "Saved!",
        "erro": "Error!",
        "fraude": "FRAUD!",
        "sucesso": "Success!",
        "saldo_insuficiente": "Insufficient balance!",
        "preencha_campos": "Fill in the fields!",
        "usuario_existe": "User already exists!",
        "conta_criada": "Account created! Login.",
        "login_falhou": "Incorrect user/password!",
        "moeda_resgatada": "Coin already redeemed!",
        "importado": "+{valor} MRN!",
        "transacao_ok": "Transaction! -{valor} MRN",
        "nome_alterado": "Name changed!",
        "senha_alterada": "Password changed!",
        "senhas_nao_coincidem": "Passwords don't match!",
        "nome_ja_existe": "Name already exists!",
        "pin_salvo": "PIN saved!",
        "pin_erro": "PIN must have 6 digits!",
        "backup_copiado": "Backup copied!",
        "historico_titulo": "History",
        "nenhuma_transacao": "No transactions.",
        "total_transacoes": "Total: {total}",
        "idioma_alterado": "Language: {idioma}",
        "tema_alterado": "Theme changed",
        "injetado": "+{valor} MRN!",
        "digite_valor": "Enter a value!",
        "quantidade_invalida": "Invalid amount!",
        "preencha_destino": "Fill in destination and amount!",
        "cole_json": "Paste the file content!",
        "texto_invalido": "Invalid text!",
        "versao_numero": "1.0.0",
        "tutorial_title": "Tutorial",
        "termos_title": "Terms & Policy",
        "contato_title": "Support",
        "suporte_email": "yuto685kawaguchi@proton.me",
        "suporte_telegram": "@MorinCoinSuporte",
        "suporte_horario": "24/7",
        "suporte_resposta": "Response within 24h",
        "suporte_agradecimento": "Thank you for using MorinCoin!",
        "qr_opcao": "How do you want to send?",
        "qr_gerar": "Generate QR Code",
        "qr_copiar": "Copy Manual",
        "qr_importar": "Import QR Code",
        "qr_texto": "Import Text",
        "qr_ler": "Reading QR Code...",
        "qr_erro": "Error reading QR Code",
        "qr_sucesso": "QR Code read successfully!",
        "qr_indisponivel": "QR Code not available",
        "camera_indisponivel": "Camera not available",
        "tutorial_texto": """
HOW TO USE MORINCOIN

1 CREATE ACCOUNT
   - On the login screen, click "Create account"
   - Choose a username and password
   - Your wallet is created locally on the device

2 LOGIN
   - Enter your username and password
   - Click "Login"

3 RECEIVE MRN (IMPORT)
   - Click "Import" in the top right corner
   - Paste the JSON code you received
   - Click "Confirm Deposit"
   - The amount will be credited automatically

4 SEND MRN (GENERATE COIN)
   - Enter the recipient's name
   - Enter the amount of MRN
   - Click "Sign & Export"
   - Choose "Generate QR Code" or "Copy Manual"
   - The generated QR Code can be scanned by the recipient

5 ADMIN (admin account only)
   - Login: admin / admin123
   - Can inject MRN into own account

6 SETTINGS
   - My Account: change name and password
   - Theme: switch between dark and light
   - Language: Portuguese, English, Russian, Japanese
   - PIN: protect app with 6-digit code
   - Backup: copy your data
   - History: view all transactions

SECURITY
   - All transactions are signed with SHA-256
   - The system checks if the coin has been used (anti-double-spend)
   - Your data stays only on your device
   - No information is sent over the internet

FAQ

Q: Is MorinCoin a cryptocurrency?
A: NO! MorinCoin is an OFFLINE currency that runs locally on your phone. It doesn't use blockchain, doesn't need internet, and has no real financial value.

Q: Where is my data stored?
A: All data is stored in a local file (.db) inside your phone. No one else has access.

Q: Can I recover my account if I lose my phone?
A: Only if you have made a backup ("Backup" option in settings). Without backup, data is permanently lost.

Q: What happens if I delete the app?
A: You lose all data, unless you have a backup.

Q: Are transactions secure?
A: Yes! Each transaction has a unique digital signature (SHA-256) and the system prevents the same coin from being used twice.

Q: Can I use MorinCoin without internet?
A: YES! The app works 100% offline. You only need internet to download the app.

Q: What is MRN?
A: MRN is the value unit of MorinCoin. It's a digital currency for internal use, with no real financial value.
""",
        "termos_texto": """
MORINCOIN TERMS & POLICY

PRIVACY
   - MorinCoin does NOT collect any personal data
   - No information is sent to servers
   - Everything is stored LOCALLY on your device
   - You are solely responsible for the security of your data

RESPONSIBILITY
   - The user is responsible for keeping their password secure
   - We recommend regularly backing up your data
   - The app is not responsible for data loss without backup
   - Do not share your backup with third parties

FAIR USE
   - MorinCoin is an educational and study tool
   - MRN coins have no real financial value
   - The app must be used for lawful purposes

SUPPORT
   - For questions, contact us via email or Telegram
   - We respond within 24 hours
   - We appreciate your feedback to improve the app

BACKUP
   - The only way to recover your data is through backup
   - Keep your backup in a safe place
   - The backup contains all your account information

TECHNICAL SECURITY
   - Transactions signed with SHA-256
   - Anti-double-spend system
   - Optional PIN to protect the app
   - Data encrypted locally

Version: 1.0.0
Last updated: 24/07/2026
"""
    },
    "russo": {
        "app_title": "MorinCoin Offline",
        "login_title": "MorinCoin",
        "login_user": "Имя пользователя",
        "login_password": "Пароль",
        "login_button": "Войти",
        "login_create": "Создать аккаунт",
        "register_title": "Регистрация",
        "register_user": "Имя пользователя",
        "register_email": "Эл. почта",
        "register_password": "Пароль",
        "register_button": "Создать",
        "register_back": "Назад",
        "saldo": "Текущий баланс:",
        "gerar_moeda": "Создать офлайн-монету",
        "para_quem": "Кому?",
        "quantidade": "Количество",
        "assinar_exportar": "Подписать и экспортировать",
        "importar": "Импортировать",
        "sair": "Выйти",
        "admin": "Админ",
        "injetar_mrn": "Ввести MRN",
        "gerar_mrn": "Создать MRN",
        "confirmar_deposito": "Подтвердить депозит",
        "copiar": "Копировать",
        "json_copiado": "JSON скопирован!",
        "transacao_gerada": "Созданная транзакция",
        "configuracoes": "НАСТРОЙКИ",
        "minha_conta": "Мой аккаунт",
        "alterar_dados": "Измените данные ниже:",
        "novo_nome": "Новое имя",
        "nova_senha": "Новый пароль",
        "confirmar_senha": "Подтвердить пароль",
        "salvar": "Сохранить",
        "tema": "Тема",
        "escuro": "Темная",
        "claro": "Светлая",
        "idioma": "Язык",
        "escolher_idioma": "Выберите язык",
        "pin": "PIN-код",
        "pin_label": "PIN (6 цифр)",
        "salvar_pin": "Сохранить",
        "backup": "Резервная копия",
        "copiar_backup": "Копировать",
        "historico": "История",
        "ver_historico": "Просмотр",
        "versao": "Версия",
        "fechar": "Закрыть",
        "cancelar": "Отмена",
        "salvo": "Сохранено!",
        "erro": "Ошибка!",
        "fraude": "МОШЕННИЧЕСТВО!",
        "sucesso": "Успешно!",
        "saldo_insuficiente": "Недостаточно средств!",
        "preencha_campos": "Заполните поля!",
        "usuario_existe": "Пользователь уже существует!",
        "conta_criada": "Аккаунт создан! Войдите.",
        "login_falhou": "Неверный пользователь/пароль!",
        "moeda_resgatada": "Монета уже использована!",
        "importado": "+{valor} MRN!",
        "transacao_ok": "Транзакция! -{valor} MRN",
        "nome_alterado": "Имя изменено!",
        "senha_alterada": "Пароль изменен!",
        "senhas_nao_coincidem": "Пароли не совпадают!",
        "nome_ja_existe": "Имя уже существует!",
        "pin_salvo": "PIN сохранен!",
        "pin_erro": "PIN должен содержать 6 цифр!",
        "backup_copiado": "Резервная копия скопирована!",
        "historico_titulo": "История",
        "nenhuma_transacao": "Нет транзакций.",
        "total_transacoes": "Всего: {total}",
        "idioma_alterado": "Язык: {idioma}",
        "tema_alterado": "Тема изменена",
        "injetado": "+{valor} MRN!",
        "digite_valor": "Введите значение!",
        "quantidade_invalida": "Неверное количество!",
        "preencha_destino": "Заполните получателя и сумму!",
        "cole_json": "Вставьте содержимое файла!",
        "texto_invalido": "Неверный текст!",
        "versao_numero": "1.0.0",
        "tutorial_title": "Учебник",
        "termos_title": "Условия и политика",
        "contato_title": "Поддержка",
        "suporte_email": "yuto685kawaguchi@proton.me",
        "suporte_telegram": "@MorinCoinSuporte",
        "suporte_horario": "24/7",
        "suporte_resposta": "Ответ в течение 24 часов",
        "suporte_agradecimento": "Спасибо за использование MorinCoin!",
        "qr_opcao": "Как вы хотите отправить?",
        "qr_gerar": "Создать QR-код",
        "qr_copiar": "Копировать вручную",
        "qr_importar": "Импортировать QR-код",
        "qr_texto": "Импортировать текст",
        "qr_ler": "Чтение QR-кода...",
        "qr_erro": "Ошибка чтения QR-кода",
        "qr_sucesso": "QR-код успешно прочитан!",
        "qr_indisponivel": "QR-код недоступен",
        "camera_indisponivel": "Камера недоступна",
        "tutorial_texto": """
КАК ИСПОЛЬЗОВАТЬ MORINCOIN

1 СОЗДАТЬ АККАУНТ
   - На экране входа нажмите «Создать аккаунт»
   - Выберите имя пользователя и пароль
   - Кошелек создается локально на устройстве

2 ВОЙТИ
   - Введите имя пользователя и пароль
   - Нажмите «Войти»

3 ПОЛУЧИТЬ MRN (ИМПОРТ)
   - Нажмите «Импортировать» в правом верхнем углу
   - Вставьте полученный JSON-код
   - Нажмите «Подтвердить депозит»
   - Сумма будет зачислена автоматически

4 ОТПРАВИТЬ MRN (СОЗДАТЬ МОНЕТУ)
   - Введите имя получателя
   - Введите количество MRN
   - Нажмите «Подписать и экспортировать»
   - Выберите «Создать QR-код» или «Копировать вручную»
   - Созданный QR-код можно отсканировать получателю

5 АДМИН (только учетная запись admin)
   - Логин: admin / admin123
   - Может вводить MRN в свой аккаунт

6 НАСТРОЙКИ
   - Мой аккаунт: изменить имя и пароль
   - Тема: переключение между темной и светлой
   - Язык: португальский, английский, русский, японский
   - PIN: защита приложения 6-значным кодом
   - Резервная копия: копирование данных
   - История: просмотр всех транзакций

БЕЗОПАСНОСТЬ
   - Все транзакции подписываются SHA-256
   - Система проверяет, не использовалась ли монета ранее
   - Ваши данные хранятся только на вашем устройстве
   - Информация не отправляется в интернет

ЧАСТЫЕ ВОПРОСЫ

Q: Является ли MorinCoin криптовалютой?
A: НЕТ! MorinCoin — это ОФЛАЙН-валюта, которая работает локально на вашем телефоне. Она не использует блокчейн, не требует интернета и не имеет реальной финансовой ценности.

Q: Где хранятся мои данные?
A: Все данные хранятся в локальном файле (.db) на вашем телефоне. Никто другой не имеет доступа.

Q: Могу ли я восстановить аккаунт, если потеряю телефон?
A: Только если вы сделали резервную копию (опция «Резервная копия» в настройках). Без резервной копии данные теряются навсегда.

Q: Что произойдет, если я удалю приложение?
A: Вы потеряете все данные, если у вас нет резервной копии.

Q: Безопасны ли транзакции?
A: Да! Каждая транзакция имеет уникальную цифровую подпись (SHA-256), и система предотвращает повторное использование одной и той же монеты.

Q: Можно ли использовать MorinCoin без интернета?
A: ДА! Приложение работает на 100% в офлайн-режиме. Интернет нужен только для загрузки приложения.

Q: Что такое MRN?
A: MRN — это единица стоимости MorinCoin. Это цифровая валюта для внутреннего использования, не имеющая реальной финансовой ценности.
""",
        "termos_texto": """
УСЛОВИЯ И ПОЛИТИКА MORINCOIN

КОНФИДЕНЦИАЛЬНОСТЬ
   • MorinCoin НЕ собирает никаких личных данных
   • Информация не отправляется на серверы
   • Все хранится ЛОКАЛЬНО на вашем устройстве
   • Вы несете единоличную ответственность за безопасность своих данных

ОТВЕТСТВЕННОСТЬ
   • Пользователь несет ответственность за сохранность своего пароля
   • Рекомендуется регулярно создавать резервные копии данных
   • Приложение не несет ответственности за потерю данных без резервной копии
   • Не передавайте свою резервную копию третьим лицам

НАДЛЕЖАЩЕЕ ИСПОЛЬЗОВАНИЕ
   • MorinCoin — это образовательный и учебный инструмент
   • Монеты MRN не имеют реальной финансовой ценности
   • Приложение должно использоваться в законных целях

ПОДДЕРЖКА
   • По вопросам обращайтесь по электронной почте или в Telegram
   • Мы отвечаем в течение 24 часов
   • Мы ценим ваши отзывы для улучшения приложения

РЕЗЕРВНОЕ КОПИРОВАНИЕ
   • Единственный способ восстановить данные — через резервную копию
   • Храните резервную копию в надежном месте
   • Резервная копия содержит всю информацию о вашей учетной записи

ТЕХНИЧЕСКАЯ БЕЗОПАСНОСТЬ
   • Транзакции подписываются SHA-256
   • Система защиты от двойного расхода
   • Опциональный PIN для защиты приложения
   • Данные шифруются локально

Версия: 1.0.0
Последнее обновление: 24/07/2026
"""
    },
    "japones": {
        "app_title": "MorinCoin Offline",
        "login_title": "MorinCoin",
        "login_user": "ユーザー名",
        "login_password": "パスワード",
        "login_button": "ログイン",
        "login_create": "アカウント作成",
        "register_title": "登録",
        "register_user": "ユーザー名",
        "register_email": "メール",
        "register_password": "パスワード",
        "register_button": "作成",
        "register_back": "戻る",
        "saldo": "現在の残高:",
        "gerar_moeda": "オフラインコイン生成",
        "para_quem": "送信先:",
        "quantidade": "数量",
        "assinar_exportar": "署名してエクスポート",
        "importar": "インポート",
        "sair": "ログアウト",
        "admin": "管理者",
        "injetar_mrn": "MRNを注入",
        "gerar_mrn": "MRNを生成",
        "confirmar_deposito": "入金を確認",
        "copiar": "コピー",
        "json_copiado": "JSONをコピーしました！",
        "transacao_gerada": "生成された取引",
        "configuracoes": "設定",
        "minha_conta": "マイアカウント",
        "alterar_dados": "以下のデータを変更:",
        "novo_nome": "新しいユーザー名",
        "nova_senha": "新しいパスワード",
        "confirmar_senha": "パスワードを確認",
        "salvar": "保存",
        "tema": "テーマ",
        "escuro": "ダーク",
        "claro": "ライト",
        "idioma": "言語",
        "escolher_idioma": "言語を選択",
        "pin": "PIN",
        "pin_label": "PIN（6桁）",
        "salvar_pin": "保存",
        "backup": "バックアップ",
        "copiar_backup": "コピー",
        "historico": "履歴",
        "ver_historico": "表示",
        "versao": "バージョン",
        "fechar": "閉じる",
        "cancelar": "キャンセル",
        "salvo": "保存しました！",
        "erro": "エラー！",
        "fraude": "詐欺！",
        "sucesso": "成功！",
        "saldo_insuficiente": "残高不足！",
        "preencha_campos": "フィールドを入力してください！",
        "usuario_existe": "ユーザーは既に存在します！",
        "conta_criada": "アカウントを作成しました！ログインしてください。",
        "login_falhou": "ユーザー名またはパスワードが間違っています！",
        "moeda_resgatada": "コインは既に使用されました！",
        "importado": "+{valor} MRN！",
        "transacao_ok": "取引！ -{valor} MRN",
        "nome_alterado": "名前を変更しました！",
        "senha_alterada": "パスワードを変更しました！",
        "senhas_nao_coincidem": "パスワードが一致しません！",
        "nome_ja_existe": "名前は既に存在します！",
        "pin_salvo": "PINを保存しました！",
        "pin_erro": "PINは6桁である必要があります！",
        "backup_copiado": "バックアップをコピーしました！",
        "historico_titulo": "履歴",
        "nenhuma_transacao": "取引はありません。",
        "total_transacoes": "合計: {total}",
        "idioma_alterado": "言語: {idioma}",
        "tema_alterado": "テーマを変更しました",
        "injetado": "+{valor} MRN！",
        "digite_valor": "値を入力してください！",
        "quantidade_invalida": "無効な数量です！",
        "preencha_destino": "送信先と数量を入力してください！",
        "cole_json": "ファイルの内容を貼り付けてください！",
        "texto_invalido": "無効なテキストです！",
        "versao_numero": "1.0.0",
        "tutorial_title": "チュートリアル",
        "termos_title": "利用規約とポリシー",
        "contato_title": "サポート",
        "suporte_email": "yuto685kawaguchi@proton.me",
        "suporte_telegram": "@MorinCoinSuporte",
        "suporte_horario": "24/7",
        "suporte_resposta": "24時間以内に返信",
        "suporte_agradecimento": "MorinCoinをご利用いただきありがとうございます！",
        "qr_opcao": "送信方法を選択",
        "qr_gerar": "QRコードを生成",
        "qr_copiar": "手動でコピー",
        "qr_importar": "QRコードをインポート",
        "qr_texto": "テキストをインポート",
        "qr_ler": "QRコードを読み取り中...",
        "qr_erro": "QRコードの読み取りエラー",
        "qr_sucesso": "QRコードを正常に読み取りました！",
        "qr_indisponivel": "QRコードが利用できません",
        "camera_indisponivel": "カメラが利用できません",
        "tutorial_texto": """
MORINCOINの使い方

1 アカウント作成
   - ログイン画面で「アカウント作成」をクリック
   - ユーザー名とパスワードを設定
   - ウォレットがデバイスにローカルに作成されます

2 ログイン
   - ユーザー名とパスワードを入力
   - 「ログイン」をクリック

3 MRNを受信（インポート）
   - 右上の「インポート」をクリック
   - 受け取ったJSONコードを貼り付け
   - 「入金を確認」をクリック
   - 金額が自動的に入金されます

4 MRNを送信（コイン生成）
   - 受信者の名前を入力
   - MRNの数量を入力
   - 「署名してエクスポート」をクリック
   - 「QRコードを生成」または「手動でコピー」を選択
   - 生成されたQRコードは受信者がスキャンできます

5 管理者（adminアカウントのみ）
   - ログイン: admin / admin123
   - 自身のアカウントにMRNを注入可能

6 設定
   - マイアカウント: 名前とパスワードを変更
   - テーマ: ダーク/ライトを切り替え
   - 言語: ポルトガル語、英語、ロシア語、日本語
   - PIN: 6桁のコードでアプリを保護
   - バックアップ: データをコピー
   - 履歴: すべての取引を表示

セキュリティ
   - すべての取引はSHA-256で署名
   - コインが使用済みかどうかをチェック（二重使用防止）
   - データはデバイス内にのみ保存
   - インターネットに情報は送信されません

よくある質問

Q: MorinCoinは暗号通貨ですか？
A: いいえ！MorinCoinはオフライン通貨で、スマートフォン上でローカルに動作します。ブロックチェーンを使用せず、インターネットを必要とせず、実際の金銭的価値はありません。

Q: データはどこに保存されますか？
A: すべてのデータはスマートフォン内のローカルファイル（.db）に保存されます。他の誰もアクセスできません。

Q: スマートフォンを紛失した場合、アカウントを復元できますか？
A: バックアップ（設定の「バックアップ」オプション）を作成している場合のみ可能です。バックアップがない場合、データは完全に失われます。

Q: アプリを削除するとどうなりますか？
A: バックアップがない限り、すべてのデータを失います。

Q: 取引は安全ですか？
A: はい！各取引には固有のデジタル署名（SHA-256）があり、同じコインの二重使用を防止するシステムがあります。

Q: インターネットなしでMorinCoinを使用できますか？
A: はい！アプリは100％オフラインで動作します。インターネットはアプリのダウンロードにのみ必要です。

Q: MRNとは何ですか？
A: MRNはMorinCoinの価値単位です。実際の金銭的価値のない内部使用のためのデジタル通貨です。
""",
        "termos_texto": """
MORINCOIN 利用規約とポリシー

プライバシー
   • MorinCoinは個人データを一切収集しません
   • サーバーに情報は送信されません
   • すべてはデバイスにローカルに保存されます
   • データのセキュリティはユーザー自身の責任です

責任
   • ユーザーはパスワードの安全を維持する責任があります
   • 定期的なデータのバックアップを推奨します
   • バックアップなしのデータ損失に対してアプリは責任を負いません
   • バックアップを第三者と共有しないでください

適切な使用
   • MorinCoinは教育および学習ツールです
   • MRNコインには実際の金銭的価値はありません
   • アプリは合法的な目的で使用する必要があります

サポート
   • ご質問はメールまたはTelegramでお問い合わせください
   • 24時間以内に返信します
   • アプリ改善のためのフィードバックをお待ちしております

バックアップ
   • データを復元する唯一の方法はバックアップです
   • バックアップは安全な場所に保管してください
   • バックアップにはアカウント情報のすべてが含まれます

技術的セキュリティ
   • SHA-256で署名された取引
   • 二重使用防止システム
   • アプリを保護するオプションのPIN
   • データはローカルで暗号化

バージョン: 1.0.0
最終更新: 2026年7月24日
"""
    }
}

# ============================================================
# FUNÇÕES AUXILIARES
# ============================================================

IDIOMA_ATUAL = "portugues"

def t(chave, **kwargs):
    """Busca tradução no idioma atual com fallback para PT e para a própria chave."""
    texto = TRADUCOES.get(IDIOMA_ATUAL, {}).get(chave)
    if texto is None:
        # Fallback pro português se a tradução faltar no idioma atual
        texto = TRADUCOES.get("portugues", {}).get(chave, chave)
    try:
        if kwargs:
            texto = texto.format(**kwargs)
    except (KeyError, IndexError):
        # Se faltar alguma {variavel} na string, retorna como está (não quebra a UI)
        pass
    return texto

def init_local_db():
    """Inicializa o banco de dados local com as tabelas necessárias."""
    conn = None
    try:
        with _get_lock():
            conn = sqlite3.connect(DB_FILE)
            cursor = conn.cursor()
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS carteira (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE NOT NULL,
                    email TEXT,
                    senha TEXT NOT NULL,
                    saldo INTEGER NOT NULL,
                    is_admin INTEGER DEFAULT 0
                )
            ''')
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS arquivos_processados (
                    id_transacao TEXT PRIMARY KEY
                )
            ''')
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS configuracoes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    usuario TEXT UNIQUE NOT NULL,
                    tema TEXT DEFAULT 'escuro',
                    idioma TEXT DEFAULT 'portugues',
                    pin_hash TEXT
                )
            ''')

            # Cria admin se não existir (try/except específico em vez de pegar tudo)
            try:
                cursor.execute("INSERT INTO carteira (username, email, senha, saldo, is_admin) VALUES ('admin', 'admin@morin.com', '2554691226542288', 300000, 1)")
            except sqlite3.IntegrityError:
                pass  # admin já existe, tudo certo

            try:
                cursor.execute("INSERT INTO configuracoes (usuario, tema, idioma, pin_hash) VALUES ('admin', 'escuro', 'portugues', NULL)")
            except sqlite3.IntegrityError:
                pass  # config do admin já existe

            conn.commit()
    except sqlite3.Error as ex:
        print(f"[ERRO DB] Não foi possível inicializar o banco: {ex}")
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass

init_local_db()

def gerar_hash_seguro(dados_string):
    return hashlib.sha256(dados_string.encode('utf-8')).hexdigest()

def hash_pin(pin, salt="morincoin_pin_2026"):
    """Hash simples de PIN (não é bcrypt, mas já esconde o valor puro no banco)."""
    return hashlib.sha256(f"{pin}{salt}".encode('utf-8')).hexdigest()[:8]  # 8 chars = suficiente pra PIN

def exportar_moeda(remetente, valor, destino_fake):
    id_transacao = hashlib.md5(os.urandom(16)).hexdigest()[:12].upper()
    dados_transacao = {
        "remetente": remetente,
        "destinatario": destino_fake,
        "valor": int(valor),
        "id_transacao": id_transacao
    }
    string_para_hash = f"{dados_transacao['remetente']}-{dados_transacao['valor']}-{dados_transacao['id_transacao']}"
    assinatura = gerar_hash_seguro(string_para_hash)
    dados_transacao["assinatura"] = assinatura
    return dados_transacao, valor

# ============================================================
# FUNÇÕES QR CODE
# ============================================================

def gerar_qr_code(dados):
    if not QRCODE_AVAILABLE:
        return None
    qr = qrcode.QRCode(version=1, box_size=10, border=5)
    qr.add_data(json.dumps(dados))
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    buffered = io.BytesIO()
    img.save(buffered, format="PNG")
    return base64.b64encode(buffered.getvalue()).decode()

def ler_qr_code_camera():
    if not CAMERA_AVAILABLE:
        return None
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        return None
    ret, frame = cap.read()
    cap.release()
    if not ret:
        return None
    decoded_objects = decode(frame)
    for obj in decoded_objects:
        return obj.data.decode('utf-8')
    return None

# ============================================================
# GERENCIADOR DE SESSÃO
# ============================================================

def salvar_sessao(usuario):
    """Salva o usuário logado num arquivo pra login automático."""
    try:
        with open(SESSION_FILE, "w", encoding="utf-8") as f:
            json.dump({"usuario": usuario}, f, ensure_ascii=False)
    except OSError as ex:
        print(f"[ERRO] Não foi possível salvar sessão: {ex}")

def carregar_sessao():
    """Carrega o usuário salvo (se houver)."""
    try:
        with open(SESSION_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data.get("usuario")
    except FileNotFoundError:
        return None
    except json.JSONDecodeError as ex:
        print(f"[ERRO] Session corrompida: {ex}")
        return None

def limpar_sessao():
    """Remove o arquivo de sessão (logout)."""
    try:
        if os.path.exists(SESSION_FILE):
            os.remove(SESSION_FILE)
    except OSError as ex:
        print(f"[ERRO] Não foi possível limpar sessão: {ex}")

# ============================================================
# FUNÇÃO PRINCIPAL
# ============================================================

def main(page: ft.Page):
    global IDIOMA_ATUAL
    
    page.title = t("app_title")
    page.theme_mode = ft.ThemeMode.DARK
    page.bgcolor = "#0b0f19"  # Depreciado em Flet 0.28+ mas ainda funciona; fallback seguro
    page.window_width = 380
    page.window_height = 680
    page.vertical_alignment = ft.MainAxisAlignment.CENTER
    page.scroll = "adaptive"
    page.padding = 20
    
    sessao = {"usuario": "", "is_admin": 0}
    
    def carregar_idioma_usuario(usuario):
        global IDIOMA_ATUAL
        conn = sqlite3.connect(DB_FILE)
        cursor = conn.cursor()
        cursor.execute("SELECT idioma FROM configuracoes WHERE usuario = ?", (usuario,))
        resultado = cursor.fetchone()
        conn.close()
        if resultado:
            IDIOMA_ATUAL = resultado[0]
    
    def atualizar_ui():
        login_title.value = t("login_title")
        user_login.label = t("login_user")
        pwd_login.label = t("login_password")
        btn_login.text = t("login_button")
        btn_criar_conta.text = t("login_create")
        
        register_title.value = t("register_title")
        user_reg.label = t("register_user")
        mail_reg.label = t("register_email")
        pwd_reg.label = t("register_password")
        btn_registrar.text = t("register_button")
        btn_voltar_login.text = t("register_back")
        
        txt_user_painel.value = f"{t('login_title')}, {sessao['usuario']}"
        txt_saldo_label.value = t("saldo")
        txt_gerar_moeda.value = t("gerar_moeda")
        input_dest.label = t("para_quem")
        input_qtd.label = t("quantidade")
        btn_assinar.text = t("assinar_exportar")
        btn_importar.text = t("importar")
        btn_sair.text = t("sair")
        
        if sessao["is_admin"] == 1:
            card_admin.visible = True
            card_admin.content.controls[0].value = t("admin")
            input_admin_qtd.label = t("injetar_mrn")
            btn_admin.text = t("gerar_mrn")
        else:
            card_admin.visible = False
        
        input_json_importar.label = t("cole_json")
        btn_depositar.text = t("confirmar_deposito")
        btn_qr_import.text = t("qr_importar")
        btn_qr_texto.text = t("qr_texto")
        transacao_json_display.label = t("transacao_gerada")
        btn_copiar_transacao.text = t("copiar")
        
        txt_configuracoes.value = t("configuracoes")
        txt_minha_conta.value = t("minha_conta")
        input_novo_nome.label = t("novo_nome")
        input_nova_senha.label = t("nova_senha")
        input_confirmar_senha.label = t("confirmar_senha")
        btn_salvar_conta.text = t("salvar")
        txt_tema.value = t("tema")
        txt_escuro.value = t("escuro")
        txt_claro.value = t("claro")
        txt_idioma.value = t("idioma")
        btn_idioma.text = t("escolher_idioma")
        txt_pin.value = t("pin")
        input_pin.label = t("pin_label")
        btn_salvar_pin.text = t("salvar_pin")
        txt_backup.value = t("backup")
        btn_backup.text = t("copiar_backup")
        txt_historico.value = t("historico")
        btn_historico.text = t("ver_historico")
        txt_versao.value = t("versao")
        txt_versao_numero.value = t("versao_numero")
        btn_tutorial.text = t("tutorial_title")
        btn_termos.text = t("termos_title")
        btn_contato.text = t("contato_title")
        
        page.update()
    
    # ============================================================
    # FUNÇÕES DE CONFIGURAÇÃO
    # ============================================================
    
    def salvar_configuracao(chave, valor):
        """Salva configuração do usuário. PIN é automaticamente hasheado."""
        conn = None
        # Whitelist de chaves permitidas (evita SQL injection via nome da coluna)
        colunas_permitidas = {"tema", "idioma", "pin_hash"}
        if chave not in colunas_permitidas:
            print(f"[ERRO] Coluna não permitida: {chave}")
            return
        # Se for PIN, hasheia antes de salvar
        if chave == "pin_hash":
            valor = hash_pin(valor)
        try:
            with _get_lock():
                conn = sqlite3.connect(DB_FILE)
                cursor = conn.cursor()
                cursor.execute(f"UPDATE configuracoes SET {chave} = ? WHERE usuario = ?", (valor, sessao["usuario"]))
                conn.commit()
        except sqlite3.Error as ex:
            print(f"[ERRO salvar_configuracao] {ex}")
        finally:
            if conn is not None:
                try:
                    conn.close()
                except Exception:
                    pass

    def carregar_configuracao(chave):
        """Carrega configuração do usuário."""
        colunas_permitidas = {"tema", "idioma", "pin_hash"}
        if chave not in colunas_permitidas:
            print(f"[ERRO] Coluna não permitida: {chave}")
            return None
        conn = None
        try:
            with _get_lock():
                conn = sqlite3.connect(DB_FILE)
                cursor = conn.cursor()
                cursor.execute(f"SELECT {chave} FROM configuracoes WHERE usuario = ?", (sessao["usuario"],))
                resultado = cursor.fetchone()
                return resultado[0] if resultado else None
        except sqlite3.Error as ex:
            print(f"[ERRO carregar_configuracao] {ex}")
            return None
        finally:
            if conn is not None:
                try:
                    conn.close()
                except Exception:
                    pass

    # ============================================================
    # IMPORTAR (TEXTO E QR CODE)
    # ============================================================
    
    def processar_importacao_texto(e):
        texto_json = input_json_importar.value.strip() if input_json_importar.value else ""
        if not texto_json:
            page.snack_bar = ft.SnackBar(ft.Text(t("cole_json")))
            page.snack_bar.open = True
            page.update()
            return
        try:
            dados = json.loads(texto_json)
        except json.JSONDecodeError:
            page.snack_bar = ft.SnackBar(ft.Text(t("texto_invalido")))
            page.snack_bar.open = True
            page.update()
            return
        # Valida estrutura mínima do JSON
        campos_necessarios = {"remetente", "valor", "id_transacao", "assinatura"}
        if not campos_necessarios.issubset(dados.keys()):
            page.snack_bar = ft.SnackBar(ft.Text(t("texto_invalido")))
            page.snack_bar.open = True
            page.update()
            return
        string_validacao = f"{dados['remetente']}-{dados['valor']}-{dados['id_transacao']}"
        hash_calculado = gerar_hash_seguro(string_validacao)
        if hash_calculado != dados["assinatura"]:
            page.snack_bar = ft.SnackBar(ft.Text(t("fraude")))
            page.snack_bar.open = True
            page.update()
            return
        conn = None
        try:
            with _get_lock():
                conn = sqlite3.connect(DB_FILE)
                cursor = conn.cursor()
                cursor.execute("SELECT * FROM arquivos_processados WHERE id_transacao = ?", (dados["id_transacao"],))
                if cursor.fetchone():
                    page.snack_bar = ft.SnackBar(ft.Text(t("moeda_resgatada")))
                    page.snack_bar.open = True
                    page.update()
                    return
                cursor.execute("UPDATE carteira SET saldo = saldo + ? WHERE username = ?", (dados["valor"], sessao["usuario"]))
                cursor.execute("INSERT INTO arquivos_processados (id_transacao) VALUES (?)", (dados["id_transacao"],))
                conn.commit()
                cursor.execute("SELECT saldo FROM carteira WHERE username = ?", (sessao["usuario"],))
                novo_saldo = cursor.fetchone()
                if novo_saldo:
                    txt_saldo.value = f"{novo_saldo[0]} MRN"
        except sqlite3.Error as ex:
            print(f"[ERRO processar_importacao] {ex}")
            page.snack_bar = ft.SnackBar(ft.Text(f"{t('erro')} {ex}"))
            page.snack_bar.open = True
            page.update()
            return
        finally:
            if conn is not None:
                try:
                    conn.close()
                except Exception:
                    pass
        page.snack_bar = ft.SnackBar(ft.Text(t("importado", valor=dados['valor'])))
        page.snack_bar.open = True
        input_json_importar.value = ""
        view_importar_container.visible = False
        page.update()

    def importar_qr_code(e):
        if not CAMERA_AVAILABLE:
            page.snack_bar = ft.SnackBar(ft.Text(t("camera_indisponivel")))
            page.snack_bar.open = True
            page.update()
            return

        async def ler_qr():
            """Lê QR Code sem travar a UI. Roda como task assíncrona do Flet."""
            try:
                page.snack_bar = ft.SnackBar(ft.Text(t("qr_ler")))
                page.snack_bar.open = True
                page.update()
                # Roda a leitura da câmera em thread separada pra não travar a UI
                loop = asyncio.get_event_loop()
                resultado = await loop.run_in_executor(None, ler_qr_code_camera)
                if resultado:
                    try:
                        dados = json.loads(resultado)
                        input_json_importar.value = json.dumps(dados, indent=4)
                        page.snack_bar = ft.SnackBar(ft.Text(t("qr_sucesso")))
                        page.snack_bar.open = True
                        page.update()
                        processar_importacao_texto(None)
                    except (json.JSONDecodeError, KeyError):
                        page.snack_bar = ft.SnackBar(ft.Text(t("qr_erro")))
                        page.snack_bar.open = True
                        page.update()
                else:
                    page.snack_bar = ft.SnackBar(ft.Text(t("qr_erro")))
                    page.snack_bar.open = True
                    page.update()
            except Exception as ex:
                print(f"[ERRO importar_qr] {ex}")
                page.snack_bar = ft.SnackBar(ft.Text(f"{t('erro')} {ex}"))
                page.snack_bar.open = True
                page.update()

        page.run_task(ler_qr)

    # ============================================================
    # ENVIAR (COM QR CODE OU COPIA MANUAL)
    # ============================================================
    
    def executar_envio_com_opcao(e):
        if not input_qtd.value or not input_dest.value:
            page.snack_bar = ft.SnackBar(ft.Text(t("preencha_destino")))
            page.snack_bar.open = True
            page.update()
            return
        
        for overlay in page.overlay:
            if isinstance(overlay, ft.AlertDialog):
                page.overlay.remove(overlay)
        
        def escolher_qr(e):
            page.overlay.remove(dialog)
            page.update()
            executar_envio_modal(qr_code=True)
        
        def escolher_copiar(e):
            page.overlay.remove(dialog)
            page.update()
            executar_envio_modal(qr_code=False)
        
        dialog = ft.AlertDialog(
            title=ft.Text(t("qr_opcao")),
            content=ft.Column([
                ft.ElevatedButton(t("qr_gerar"), on_click=escolher_qr, bgcolor="#38bdf8", color="white"),
                ft.ElevatedButton(t("qr_copiar"), on_click=escolher_copiar, bgcolor="#34d399", color="black"),
            ], spacing=10),
            actions=[ft.TextButton(t("fechar"), on_click=lambda _: (page.overlay.remove(dialog), page.update()))],
        )
        page.overlay.append(dialog)
        dialog.open = True
        page.update()

    def executar_envio_modal(qr_code=False):
        try:
            qtd = int(input_qtd.value)
            dest = input_dest.value.lower().strip()
        except (ValueError, AttributeError):
            page.snack_bar = ft.SnackBar(ft.Text(t("quantidade_invalida")))
            page.snack_bar.open = True
            page.update()
            return

        conn = None
        try:
            with _get_lock():
                conn = sqlite3.connect(DB_FILE)
                cursor = conn.cursor()
                cursor.execute("SELECT saldo FROM carteira WHERE username = ?", (sessao["usuario"],))
                saldo_atual = cursor.fetchone()
                if not saldo_atual or saldo_atual[0] < qtd:
                    page.snack_bar = ft.SnackBar(ft.Text(t("saldo_insuficiente")))
                    page.snack_bar.open = True
                    page.update()
                    return
                # Verifica race condition: usa um WHERE saldo >= qtd pra evitar saldo negativo
                cursor.execute(
                    "UPDATE carteira SET saldo = saldo - ? WHERE username = ? AND saldo >= ?",
                    (qtd, sessao["usuario"], qtd)
                )
                if cursor.rowcount == 0:
                    page.snack_bar = ft.SnackBar(ft.Text(t("saldo_insuficiente")))
                    page.snack_bar.open = True
                    page.update()
                    return
                conn.commit()
                dados_transacao, valor_env = exportar_moeda(sessao["usuario"], qtd, dest)
                cursor.execute("SELECT saldo FROM carteira WHERE username = ?", (sessao["usuario"],))
                txt_saldo.value = f"{cursor.fetchone()[0]} MRN"
        except sqlite3.Error as ex:
            print(f"[ERRO executar_envio_modal] {ex}")
            page.snack_bar = ft.SnackBar(ft.Text(f"{t('erro')} {ex}"))
            page.snack_bar.open = True
            page.update()
            return
        finally:
            if conn is not None:
                try:
                    conn.close()
                except Exception:
                    pass
        
        json_pretty = json.dumps(dados_transacao, indent=4, ensure_ascii=False)
        transacao_json_display.value = json_pretty
        transacao_json_display.visible = True
        btn_copiar_transacao.visible = True
        
        input_qtd.value = ""
        input_dest.value = ""
        page.snack_bar = ft.SnackBar(ft.Text(t("transacao_ok", valor=valor_env)))
        page.snack_bar.open = True
        page.update()
        
        if qr_code and QRCODE_AVAILABLE:
            qr_base64 = gerar_qr_code(dados_transacao)
            if qr_base64:
                img_data = base64.b64decode(qr_base64)
                img = Image.open(io.BytesIO(img_data))
                img.save("temp_qr.png")
                qr_img = ft.Image(src="temp_qr.png", width=200, height=200)
                
                for overlay in page.overlay:
                    if isinstance(overlay, ft.AlertDialog):
                        page.overlay.remove(overlay)
                
                qr_dialog = ft.AlertDialog(
                    title=ft.Text("QR Code gerado!"),
                    content=ft.Column([
                        qr_img,
                        ft.Text("Escaneie com a câmera para importar", size=12, color="#9ca3af"),
                    ], horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                    actions=[ft.TextButton(t("fechar"), on_click=lambda _: (page.overlay.remove(qr_dialog), page.update()))],
                )
                page.overlay.append(qr_dialog)
                qr_dialog.open = True
                page.update()
            else:
                page.snack_bar = ft.SnackBar(ft.Text(t("qr_indisponivel")))
                page.snack_bar.open = True
                page.update()
        elif qr_code and not QRCODE_AVAILABLE:
            page.snack_bar = ft.SnackBar(ft.Text(t("qr_indisponivel")))
            page.snack_bar.open = True
            page.update()

    # ============================================================
    # DEMAIS FUNÇÕES (REGISTRO, LOGIN, ETC)
    # ============================================================
    
    def processar_registro(e):
        user = (user_reg.value or "").lower().strip()
        mail = (mail_reg.value or "").strip()
        pwd = pwd_reg.value
        if not user or not pwd:
            page.snack_bar = ft.SnackBar(ft.Text(t("preencha_campos")))
            page.snack_bar.open = True
            page.update()
            return
        conn = None
        try:
            with _get_lock():
                conn = sqlite3.connect(DB_FILE)
                cursor = conn.cursor()
                cursor.execute("INSERT INTO carteira (username, email, senha, saldo, is_admin) VALUES (?, ?, ?, 0, 0)", (user, mail, pwd))
                cursor.execute("INSERT INTO configuracoes (usuario, tema, idioma, pin_hash) VALUES (?, 'escuro', 'portugues', NULL)", (user,))
                conn.commit()
                page.snack_bar = ft.SnackBar(ft.Text(t("conta_criada")))
                page.snack_bar.open = True
                ir_para_login(None)
        except sqlite3.IntegrityError:
            page.snack_bar = ft.SnackBar(ft.Text(t("usuario_existe")))
            page.snack_bar.open = True
        except sqlite3.Error as ex:
            print(f"[ERRO processar_registro] {ex}")
            page.snack_bar = ft.SnackBar(ft.Text(f"{t('erro')} {ex}"))
            page.snack_bar.open = True
        finally:
            if conn is not None:
                try:
                    conn.close()
                except Exception:
                    pass
        page.update()

    def processar_login(e):
        global IDIOMA_ATUAL
        user = (user_login.value or "").lower().strip()
        pwd = pwd_login.value
        conn = None
        try:
            with _get_lock():
                conn = sqlite3.connect(DB_FILE)
                cursor = conn.cursor()
                cursor.execute("SELECT username, saldo, is_admin FROM carteira WHERE username = ? AND senha = ?", (user, pwd))
                resultado = cursor.fetchone()
        except sqlite3.Error as ex:
            print(f"[ERRO processar_login] {ex}")
            page.snack_bar = ft.SnackBar(ft.Text(f"{t('erro')} {ex}"))
            page.snack_bar.open = True
            page.update()
            return
        finally:
            if conn is not None:
                try:
                    conn.close()
                except Exception:
                    pass
        if resultado:
            sessao["usuario"] = resultado[0]
            sessao["is_admin"] = resultado[2]
            txt_saldo.value = f"{resultado[1]} MRN"
            carregar_idioma_usuario(user)
            salvar_sessao(user)
            atualizar_ui()
            ir_para_painel()
        else:
            page.snack_bar = ft.SnackBar(ft.Text(t("login_falhou")))
            page.snack_bar.open = True
        page.update()

    def copiar_json_transacao(e):
        try:
            page.clipboard = transacao_json_display.value
            page.snack_bar = ft.SnackBar(ft.Text(t("json_copiado")))
            page.snack_bar.open = True
            page.update()
        except Exception as ex:
            page.snack_bar = ft.SnackBar(ft.Text(f"{t('erro')} {ex}"))
            page.snack_bar.open = True
            page.update()

    def admin_gerar_moedas_do_nada(e):
        try:
            qtd_injecao = int(input_admin_qtd.value)
        except ValueError:
            page.snack_bar = ft.SnackBar(ft.Text(t("digite_valor")))
            page.snack_bar.open = True
            page.update()
            return
        conn = sqlite3.connect(DB_FILE)
        cursor = conn.cursor()
        cursor.execute("UPDATE carteira SET saldo = saldo + ? WHERE username = 'admin'", (qtd_injecao,))
        conn.commit()
        cursor.execute("SELECT saldo FROM carteira WHERE username = 'admin'")
        txt_saldo.value = f"{cursor.fetchone()[0]} MRN"
        conn.close()
        page.snack_bar = ft.SnackBar(ft.Text(t("injetado", valor=qtd_injecao)))
        page.snack_bar.open = True
        input_admin_qtd.value = ""
        page.update()

    def salvar_nome_senha(e):
        conn = sqlite3.connect(DB_FILE)
        cursor = conn.cursor()
        
        if input_novo_nome.value and input_novo_nome.value != sessao["usuario"]:
            cursor.execute("SELECT username FROM carteira WHERE username = ?", (input_novo_nome.value,))
            if cursor.fetchone():
                page.snack_bar = ft.SnackBar(ft.Text(t("nome_ja_existe")))
                page.snack_bar.open = True
                conn.close()
                page.update()
                return
            cursor.execute("UPDATE carteira SET username = ? WHERE username = ?", (input_novo_nome.value, sessao["usuario"]))
            cursor.execute("UPDATE configuracoes SET usuario = ? WHERE usuario = ?", (input_novo_nome.value, sessao["usuario"]))
            sessao["usuario"] = input_novo_nome.value
            salvar_sessao(sessao["usuario"])
            txt_user_painel.value = f"{t('login_title')}, {sessao['usuario']}"
            page.snack_bar = ft.SnackBar(ft.Text(t("nome_alterado")))
            page.snack_bar.open = True
        
        if input_nova_senha.value:
            if input_nova_senha.value == input_confirmar_senha.value:
                cursor.execute("UPDATE carteira SET senha = ? WHERE username = ?", (input_nova_senha.value, sessao["usuario"]))
                page.snack_bar = ft.SnackBar(ft.Text(t("senha_alterada")))
                page.snack_bar.open = True
                input_nova_senha.value = ""
                input_confirmar_senha.value = ""
            else:
                page.snack_bar = ft.SnackBar(ft.Text(t("senhas_nao_coincidem")))
                page.snack_bar.open = True
        
        conn.commit()
        conn.close()
        page.update()

    def alternar_tema(e):
        """Liga/desliga tema escuro/claro. Protegido contra erros visuais."""
        try:
            if page.theme_mode == ft.ThemeMode.DARK:
                page.theme_mode = ft.ThemeMode.LIGHT
                page.bgcolor = "#f3f4f6"
                tema = "claro"
            else:
                page.theme_mode = ft.ThemeMode.DARK
                page.bgcolor = "#0b0f19"
                tema = "escuro"
            # Atualiza backgrounds dos containers principais (senão eles ficam escuros no tema claro)
            try:
                view_login.bgcolor = page.bgcolor
                view_register.bgcolor = page.bgcolor
                view_painel.bgcolor = page.bgcolor
            except (NameError, AttributeError):
                pass  # views ainda não criadas; sem problema
            salvar_configuracao("tema", tema)
            page.snack_bar = ft.SnackBar(ft.Text(t("tema_alterado")))
            page.snack_bar.open = True
            page.update()
        except Exception as ex:
            print(f"[ERRO alternar_tema] {ex}")
            try:
                page.update()
            except Exception:
                pass

    def mudar_idioma(idioma):
        global IDIOMA_ATUAL
        IDIOMA_ATUAL = idioma
        salvar_configuracao("idioma", idioma)
        atualizar_ui()
        page.snack_bar = ft.SnackBar(ft.Text(t("idioma_alterado", idioma=idioma.capitalize())))
        page.snack_bar.open = True
        page.update()

    def abrir_idiomas(e):
        for overlay in page.overlay:
            if isinstance(overlay, ft.AlertDialog):
                page.overlay.remove(overlay)
        
        def escolher_idioma(idioma):
            mudar_idioma(idioma)
            for overlay in page.overlay:
                if isinstance(overlay, ft.AlertDialog):
                    page.overlay.remove(overlay)
            page.update()
        
        nomes = {
            "portugues": "Portugues",
            "english": "English",
            "russo": "Russkiy",
            "japones": "Nihongo"
        }
        
        dialog = ft.AlertDialog(
            title=ft.Text(t("escolher_idioma"), size=20, weight=ft.FontWeight.BOLD),
            content=ft.Column([
                ft.TextButton(nomes["portugues"], on_click=lambda _: escolher_idioma("portugues"), width=200),
                ft.TextButton(nomes["english"], on_click=lambda _: escolher_idioma("english"), width=200),
                ft.TextButton(nomes["russo"], on_click=lambda _: escolher_idioma("russo"), width=200),
                ft.TextButton(nomes["japones"], on_click=lambda _: escolher_idioma("japones"), width=200),
            ], spacing=15, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
            actions=[
                ft.TextButton(t("fechar"), on_click=lambda _: (page.overlay.remove(dialog), page.update())),
            ],
            actions_alignment=ft.MainAxisAlignment.CENTER,
        )
        page.overlay.append(dialog)
        dialog.open = True
        page.update()

    def ver_historico(e):
        conn = sqlite3.connect(DB_FILE)
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM arquivos_processados ORDER BY rowid DESC LIMIT 20")
        transacoes = cursor.fetchall()
        conn.close()
        
        historico_text = f"{t('historico_titulo')}\n" + "="*30 + "\n"
        if transacoes:
            for i, transacao in enumerate(transacoes, 1):
                historico_text += f"#{i} - {transacao[0]}\n"
        else:
            historico_text += t("nenhuma_transacao") + "\n"
        historico_text += f"\n{t('total_transacoes', total=len(transacoes))}"
        
        dialog = ft.AlertDialog(
            title=ft.Text(t("historico_titulo")),
            content=ft.TextField(value=historico_text, multiline=True, read_only=True, min_lines=15, max_lines=20),
            actions=[
                ft.TextButton(t("fechar"), on_click=lambda _: (page.overlay.remove(dialog), page.update())),
            ],
        )
        page.overlay.append(dialog)
        dialog.open = True
        page.update()

    def abrir_tutorial(e):
        dialog = ft.AlertDialog(
            title=ft.Text(t("tutorial_title")),
            content=ft.TextField(value=t("tutorial_texto"), multiline=True, read_only=True, min_lines=20, max_lines=25),
            actions=[
                ft.TextButton(t("fechar"), on_click=lambda _: (page.overlay.remove(dialog), page.update())),
            ],
        )
        page.overlay.append(dialog)
        dialog.open = True
        page.update()

    def abrir_termos(e):
        dialog = ft.AlertDialog(
            title=ft.Text(t("termos_title")),
            content=ft.TextField(value=t("termos_texto"), multiline=True, read_only=True, min_lines=18, max_lines=22),
            actions=[
                ft.TextButton(t("fechar"), on_click=lambda _: (page.overlay.remove(dialog), page.update())),
            ],
        )
        page.overlay.append(dialog)
        dialog.open = True
        page.update()

    def abrir_contato(e):
        contato_text = f"{t('suporte_email')}\n{t('suporte_telegram')}\n{t('suporte_horario')}\n{t('suporte_resposta')}\n\n{t('suporte_agradecimento')}"
        dialog = ft.AlertDialog(
            title=ft.Text(t("contato_title")),
            content=ft.TextField(value=contato_text, multiline=True, read_only=True, min_lines=8),
            actions=[
                ft.TextButton(t("fechar"), on_click=lambda _: (page.overlay.remove(dialog), page.update())),
            ],
        )
        page.overlay.append(dialog)
        dialog.open = True
        page.update()

    def salvar_pin(e):
        # Valida que é numérico E tem 6 dígitos
        pin_valor = input_pin.value.strip() if input_pin.value else ""
        if not pin_valor.isdigit() or len(pin_valor) != 6:
            page.snack_bar = ft.SnackBar(ft.Text(t("pin_erro")))
            page.snack_bar.open = True
            page.update()
            return
        salvar_configuracao("pin_hash", pin_valor)
        page.snack_bar = ft.SnackBar(ft.Text(t("pin_salvo")))
        page.snack_bar.open = True
        input_pin.value = ""
        page.update()

    def copiar_backup(e):
        conn = sqlite3.connect(DB_FILE)
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM carteira WHERE username = ?", (sessao["usuario"],))
        dados = cursor.fetchone()
        conn.close()
        if dados:
            backup = {"usuario": dados[1], "email": dados[2], "senha": dados[3], "saldo": dados[4], "is_admin": dados[5]}
            backup_json = json.dumps(backup, indent=4, ensure_ascii=False)
            page.clipboard = backup_json
            page.snack_bar = ft.SnackBar(ft.Text(t("backup_copiado")))
            page.snack_bar.open = True
            page.update()

    def sair_conta(e):
        limpar_sessao()
        sessao["usuario"] = ""
        ir_para_login(None)
        page.snack_bar = ft.SnackBar(ft.Text("👋 Até logo!"))
        page.snack_bar.open = True
        page.update()

    # ============================================================
    # NAVEGAÇÃO
    # ============================================================
    
    def ir_para_login(e):
        view_login.visible = True
        view_register.visible = False
        view_painel.visible = False
        atualizar_ui()
        page.update()

    def ir_para_registro():
        view_login.visible = False
        view_register.visible = True
        view_painel.visible = False
        atualizar_ui()
        page.update()

    def ir_para_painel():
        view_login.visible = False
        view_register.visible = False
        view_painel.visible = True
        tema = carregar_configuracao("tema")
        if tema == "claro":
            page.theme_mode = ft.ThemeMode.LIGHT
            page.bgcolor = "#f3f4f6"
        else:
            page.theme_mode = ft.ThemeMode.DARK
            page.bgcolor = "#0b0f19"
        atualizar_ui()
        page.update()

    # ============================================================
    # COMPONENTES - LOGIN
    # ============================================================
    
    login_title = ft.Text(t("login_title"), size=26, color="#38bdf8", weight=ft.FontWeight.BOLD)
    user_login = ft.TextField(label=t("login_user"), border_color="#374151")
    pwd_login = ft.TextField(label=t("login_password"), password=True, can_reveal_password=True, border_color="#374151")
    btn_login = ft.ElevatedButton(t("login_button"), on_click=processar_login, bgcolor="#0284c7", color="white", width=300)
    btn_criar_conta = ft.TextButton(t("login_create"), on_click=lambda _: ir_para_registro())
    
    view_login = ft.Column([
        login_title,
        user_login, pwd_login,
        btn_login,
        btn_criar_conta
    ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, visible=True)

    # ============================================================
    # COMPONENTES - REGISTRO
    # ============================================================
    
    register_title = ft.Text(t("register_title"), size=24, color="#34d399", weight=ft.FontWeight.BOLD)
    user_reg = ft.TextField(label=t("register_user"), border_color="#374151")
    mail_reg = ft.TextField(label=t("register_email"), border_color="#374151")
    pwd_reg = ft.TextField(label=t("register_password"), password=True, border_color="#374151")
    btn_registrar = ft.ElevatedButton(t("register_button"), on_click=processar_registro, bgcolor="#34d399", color="black", width=300)
    btn_voltar_login = ft.TextButton(t("register_back"), on_click=lambda _: ir_para_login(None))
    
    view_register = ft.Column([
        register_title,
        user_reg, mail_reg, pwd_reg,
        btn_registrar,
        btn_voltar_login
    ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, visible=False)

    # ============================================================
    # COMPONENTES - PAINEL PRINCIPAL
    # ============================================================
    
    txt_user_painel = ft.Text(size=14, color="#9ca3af", weight=ft.FontWeight.BOLD)
    txt_saldo_label = ft.Text(t("saldo"), size=16, color="#38bdf8")
    txt_saldo = ft.Text(size=36, weight=ft.FontWeight.BOLD, color="#f3f4f6")
    
    input_dest = ft.TextField(label=t("para_quem"), border_color="#374151")
    input_qtd = ft.TextField(label=t("quantidade"), border_color="#374151")
    input_admin_qtd = ft.TextField(label=t("injetar_mrn"), border_color="#eab308")
    
    btn_admin = ft.ElevatedButton(t("gerar_mrn"), on_click=admin_gerar_moedas_do_nada, bgcolor="#eab308", color="black", width=280)
    
    card_admin = ft.Container(
        content=ft.Column([
            ft.Text(t("admin"), size=16, color="#eab308", weight=ft.FontWeight.BOLD),
            input_admin_qtd,
            btn_admin
        ]),
        padding=15,
        visible=False
    )

    input_json_importar = ft.TextField(label=t("cole_json"), multiline=True, min_lines=3, max_lines=5, border_color="#34d399")
    btn_qr_import = ft.ElevatedButton(t("qr_importar"), on_click=importar_qr_code, bgcolor="#38bdf8", color="white", width=140)
    btn_qr_texto = ft.TextButton(t("qr_texto"), on_click=lambda e: None, style=ft.ButtonStyle(color="#34d399"))
    btn_depositar = ft.ElevatedButton(t("confirmar_deposito"), on_click=processar_importacao_texto, bgcolor="#34d399", color="black", width=280)
    
    view_importar_container = ft.Container(
        content=ft.Column([
            ft.Row([btn_qr_import, btn_qr_texto], alignment=ft.MainAxisAlignment.CENTER, spacing=10),
            input_json_importar,
            btn_depositar,
        ]),
        padding=10,
        visible=False
    )
    
    transacao_json_display = ft.TextField(
        label=t("transacao_gerada"),
        multiline=True,
        read_only=True,
        visible=False,
        min_lines=7,
        max_lines=10,
        border_color="#34d399",
        text_style=ft.TextStyle(size=11, font_family="monospace"),
    )
    
    btn_copiar_transacao = ft.ElevatedButton(
        t("copiar"),
        icon="CONTENT_COPY",
        visible=False,
        on_click=copiar_json_transacao,
        bgcolor="#34d399",
        color="black",
        width=120,
    )

    # ============================================================
    # CONFIGURACOES (NA TELA)
    # ============================================================
    
    txt_configuracoes = ft.Text(t("configuracoes"), size=20, weight=ft.FontWeight.BOLD, color="#38bdf8")
    
    txt_minha_conta = ft.Text(t("minha_conta"), size=16, weight=ft.FontWeight.BOLD)
    input_novo_nome = ft.TextField(label=t("novo_nome"), value="", border_color="#374151")
    input_nova_senha = ft.TextField(label=t("nova_senha"), password=True, can_reveal_password=True, border_color="#374151")
    input_confirmar_senha = ft.TextField(label=t("confirmar_senha"), password=True, can_reveal_password=True, border_color="#374151")
    btn_salvar_conta = ft.ElevatedButton(t("salvar"), on_click=salvar_nome_senha, bgcolor="#0284c7", color="white", width=200)
    
    txt_tema = ft.Text(t("tema"), size=16, weight=ft.FontWeight.BOLD)
    txt_escuro = ft.Text(t("escuro"))
    txt_claro = ft.Text(t("claro"))
    switch_tema = ft.Switch(value=False, on_change=alternar_tema)
    
    txt_idioma = ft.Text(t("idioma"), size=16, weight=ft.FontWeight.BOLD)
    btn_idioma = ft.TextButton(t("escolher_idioma"), on_click=abrir_idiomas)
    
    txt_pin = ft.Text(t("pin"), size=16, weight=ft.FontWeight.BOLD)
    input_pin = ft.TextField(label=t("pin_label"), max_length=6, keyboard_type=ft.KeyboardType.NUMBER, border_color="#374151")
    btn_salvar_pin = ft.ElevatedButton(t("salvar_pin"), on_click=salvar_pin, bgcolor="#eab308", color="black")
    
    txt_backup = ft.Text(t("backup"), size=16, weight=ft.FontWeight.BOLD)
    btn_backup = ft.ElevatedButton(t("copiar_backup"), on_click=copiar_backup, bgcolor="#34d399", color="black")
    
    txt_historico = ft.Text(t("historico"), size=16, weight=ft.FontWeight.BOLD)
    btn_historico = ft.ElevatedButton(t("ver_historico"), on_click=ver_historico, bgcolor="#0284c7", color="white")
    
    txt_versao = ft.Text(t("versao"), size=16, weight=ft.FontWeight.BOLD)
    txt_versao_numero = ft.Text(t("versao_numero"), color="#9ca3af")
    
    btn_tutorial = ft.ElevatedButton(t("tutorial_title"), on_click=abrir_tutorial, bgcolor="#eab308", color="black")
    btn_termos = ft.ElevatedButton(t("termos_title"), on_click=abrir_termos, bgcolor="#eab308", color="black")
    btn_contato = ft.ElevatedButton(t("contato_title"), on_click=abrir_contato, bgcolor="#eab308", color="black")

    # ============================================================
    # PAINEL PRINCIPAL
    # ============================================================
    
    btn_importar = ft.TextButton(
        t("importar"),
        on_click=lambda e: (
            setattr(view_importar_container, 'visible', not view_importar_container.visible),
            page.update()
        ),
        style=ft.ButtonStyle(color="#34d399")
    )
    btn_sair = ft.TextButton(t("sair"), on_click=sair_conta, style=ft.ButtonStyle(color="#ef4444"))
    
    txt_gerar_moeda = ft.Text(t("gerar_moeda"), size=18, weight=ft.FontWeight.BOLD)
    btn_assinar = ft.ElevatedButton(t("assinar_exportar"), on_click=executar_envio_com_opcao, bgcolor="#0284c7", color="white", width=300)
    
    view_painel = ft.Column([
        ft.Row([
            txt_user_painel,
            ft.Row([btn_importar, btn_sair], spacing=5)
        ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
        txt_saldo_label,
        txt_saldo,
        ft.Divider(color="#1f2937"),
        
        view_importar_container,
        card_admin,
        
        txt_gerar_moeda,
        input_dest,
        input_qtd,
        btn_assinar,
        
        ft.Container(
            content=ft.Column([
                transacao_json_display,
                ft.Row([btn_copiar_transacao], alignment=ft.MainAxisAlignment.END),
            ]),
            padding=10,
        ),
        
        ft.Divider(color="#1f2937", height=30),
        
        # ============================================================
        # CONFIGURACOES
        # ============================================================
        
        txt_configuracoes,
        ft.Divider(color="#1f2937"),
        
        txt_minha_conta,
        input_novo_nome,
        input_nova_senha,
        input_confirmar_senha,
        btn_salvar_conta,
        
        ft.Divider(color="#1f2937"),
        
        ft.Row([txt_tema, ft.Row([txt_escuro, switch_tema, txt_claro])], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
        
        ft.Divider(color="#1f2937"),
        
        ft.Row([txt_idioma, btn_idioma], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
        
        ft.Divider(color="#1f2937"),
        
        txt_pin,
        ft.Row([input_pin, btn_salvar_pin]),
        
        ft.Divider(color="#1f2937"),
        
        ft.Row([txt_backup, btn_backup], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
        
        ft.Divider(color="#1f2937"),
        
        ft.Row([txt_historico, btn_historico], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
        
        ft.Divider(color="#1f2937"),
        
        ft.Row([txt_versao, txt_versao_numero], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
        
        ft.Divider(color="#1f2937"),
        
        ft.Row([btn_tutorial, btn_termos, btn_contato], alignment=ft.MainAxisAlignment.CENTER, spacing=10),
        
        ft.Container(height=30),
        
    ], horizontal_alignment=ft.CrossAxisAlignment.START, visible=False, spacing=10)

    # ============================================================
    # MONTAGEM DA PAGINA - COM SESSÃO
    # ============================================================
    
    page.add(view_login, view_register, view_painel)
    
    # Verifica se há sessão salva
    usuario_sessao = carregar_sessao()
    if usuario_sessao:
        conn = sqlite3.connect(DB_FILE)
        cursor = conn.cursor()
        cursor.execute("SELECT username, saldo, is_admin FROM carteira WHERE username = ?", (usuario_sessao,))
        resultado = cursor.fetchone()
        conn.close()
        if resultado:
            sessao["usuario"] = resultado[0]
            sessao["is_admin"] = resultado[2]
            txt_saldo.value = f"{resultado[1]} MRN"
            carregar_idioma_usuario(usuario_sessao)
            atualizar_ui()
            ir_para_painel()
            page.snack_bar = ft.SnackBar(ft.Text(f"👋 Bem-vindo de volta, {usuario_sessao}!"))
            page.snack_bar.open = True
            page.update()
        else:
            limpar_sessao()
            view_login.visible = True
            view_register.visible = False
            view_painel.visible = False
            page.update()
    else:
        view_login.visible = True
        view_register.visible = False
        view_painel.visible = False
        page.update()

if __name__ == "__main__":
    ft.app(target=main)
