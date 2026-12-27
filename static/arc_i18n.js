// Interface texts. EN is the reference; PT (Portugal), ES (Spain) and FR (Switzerland) follow the same keys.
const T = {
en: {
  prog_in_use: "Version in use",
  setup_h: "Setup", setup_intro: "A few choices before the first invoice. They decide how dates, folders and file names look. You can open this page again from Settings.",
  setup_lang: "Program language", setup_business: "Business or person name", setup_datefmt: "Date format",
  setup_datefmt_help: "Used on screen and in file names. In file names the slashes become hyphens.",
  setup_month: "Month folders", setup_locked_folders: "Fixed: invoices are already filed with these folder names.",
  setup_save: "Save and start", setup_again: "Open setup again",
  date_ph_DMY: "DD/MM/YYYY", date_ph_MDY: "MM/DD/YYYY", date_ph_YMD: "YYYY-MM-DD", src_es_qr: "Spanish QR code",
  add_files: "+ Add files", col_file: "File", col_new_name: "New name", file_selected: "File selected", n_ready: "ready to file",
  need_party: "name missing", need_date: "date missing", need_number: "number missing", need_tax: "check the tax number",
  need_guessed: "name read from the text: check it", need_cancelled: "cancelled invoice", need_reading: "reading...", discarded_one: "{f} discarded (Ctrl+Z to bring it back)", warn_future: "date is in the future: check it", warn_old: "date is more than 2 years ago: check it", warn_total: "total missing", exp_waiting: "{n} invoice(s) dated in this period are still in the inbox, not filed. File them first so the period is complete.", try_again: "Try again", unified: "Merged the same supplier/client written in different ways: {x}", file_this: "File this invoice", fv_file_anyway_q: "This still needs a look: {x}. File it anyway?", fv_dup_q: "This invoice is already in the archive. File it again anyway?", doc_type: "Document type", number_doc: "Document number / reference", warn_tax: "tax number fails its check digit (you can still file it)", dt_invoice: "Invoice", dt_invoice_receipt: "Invoice-receipt", dt_simplified: "Simplified invoice", dt_receipt: "Receipt", dt_credit_note: "Credit note", dt_debit_note: "Debit note", dt_sale_slip: "Sales slip", dt_state_payment: "Payment to the State", dt_bank_transfer: "Bank transfer", dt_direct_debit: "Direct debit", dt_bank_statement: "Bank statement", dt_proforma: "Quote / pro forma", dt_contract: "Contract", dt_other: "Other document", undo_nothing: "Nothing to undo", undone: "Undone", undo_edit: "Change in", undo_ticks: "Ticks", undo_filing: "Filing of {n} invoice(s)", undo_hint: "Ctrl+Z to undo", need_dup: "already in the archive", dup_sent: "already sent to the accountant", sent_on: "Sent to the accountant on {d}. Its accounting copy was cleared; the supplier/client copy is kept.", exp_unsent: "Only invoices not sent yet", exp_clear: "After the zip: mark them as sent and empty them from the accounting folder", exp_clear_help: "The supplier and client folders keep every invoice, and a copy of the zip stays in _archive/Sent. The accounting folder then only holds what still has to be sent, including late invoices for a month already sent.", exp_cleared: "{n} invoice(s) marked as sent and removed from the accounting folder.", same_party: "{n} more invoice(s) from {p} in the inbox", same_copy: "Give them this category and paid", same_copied: "Copied to {n} invoice(s)", same_tick: "Tick them all", same_file: "File all {n}", same_file_q: "File {n} invoice(s) from this supplier now?", same_wait: "{n} still need a check and stay in the inbox.", same_none_ready: "None of them is ready yet: fill in the fields marked in red first.", upd_install_btn: "Install an update (zip file)", upd_folder_btn: "...or an unzipped update folder", upd_pick_help: "Zip: click the file once and press Open (do not double-click into it). Folder: choose the folder you unzipped and press Upload. You can also drag either one onto the window.", upd_not_update: "No Property Investor update found in what you chose. Choose the UPDATE zip itself, or the whole unzipped folder.", upd_older: "This update ({v}) is older than the program installed. Nothing was changed.", upd_same: "This update ({v}) is already in use.", upd_failed: "The update could not be installed.", upd_restart_manual: "Close and open the program to use the update.", upd_done_t: "Update installed", upd_done: "{v} is ready. Restart the program to use it.", upd_restart: "Restart now", upd_later: "Later", upd_restarting: "Restarting...", back_inbox: "Back to inbox", zoom: "Zoom", fv_ready: "Ready to file", cat_presets: ["Electricity", "Water", "Gas", "Phone and internet", "Fuel", "Tolls and parking", "Restaurant", "Travel and lodging", "Equipment", "Software and subscriptions", "Rent", "Insurance", "Office supplies", "Accountant and fees", "Bank fees", "Taxes", "Marketing", "Services sold"], src_reading: "Reading", refresh: "Refresh", reading_count: "Reading {n} of {t}",
  already_filed: "Already in the archive.", file_anyway: "File anyway", filed_n: "filed", dup_n: "already in the archive", err_n: "not filed",
  lib_error_title: "The archive folder cannot be used",
  lib_error_body: "Windows did not let the program write to this folder. This often happens when Controlled folder access (Windows Security) protects Documents. Choose another folder, for example C:\\Property Investor, or allow Property Investor in Windows Security.",
  choose_folder: "Choose another folder", err_upload: "The files could not be added to the inbox.", err_library: "The archive folder cannot be used.",
  dest_title: "Filed in", folder_lang_label: "Language of the folder names", folder_lang_help: "Fixed at the first filing so existing folders never move.",
  select_all: "Select all", inbox_hint: "Every file is read on its own. Fix the fields marked in red, then file them all at once.",
  prog_location: "Program folder", install_btn: "Install on this computer",
  install_q: "Copy the program to the programs folder of this computer, with shortcuts on the desktop and in the Start menu? It then reopens from there. Your documents and settings are kept.",
  install_done: "Installed. The program reopens from its new place.", err_install: "The installation did not work:", err_install_windows: "Installing is only needed on Windows.",
  set_program: "Program", prog_build: "Installed build", open_update: "Open the update folder",
  prog_update_active: "Update in use, built", prog_update_none: "No update installed.",
  prog_update_old: "The files in the update folder are older than this program and are ignored. You can delete them.",
  prog_update_broken: "The update could not be loaded, so the built-in files are in use. Replace or delete the update files.",
  prog_update_nobuild: "The update folder has program files but no BUILD.txt, so they are ignored. Unzip the whole update again.",
  prog_update_help: "To install an update: close the program, unzip PropertyInvestor-update.zip into the update folder (replace the files), open the program. A full new download always works too.",
  by: "by Eiger Visuals",
  tab_inbox: "Inbox", tab_archive: "Archive", tab_export: "Export", tab_settings: "Settings",
  drop_title: "Drop PDFs or scans here",
  drop_sub: "or save them from your scanner app to the inbox folder:",
  open_folder: "Open folder", choose: "Choose", open: "Open",
  inbox_empty: "The inbox is empty. New files appear here by themselves.",
  pick_file: "Pick a file on the left to check it and file it.",
  src_at_qr: "AT QR code", src_swiss_qr: "Swiss QR-bill", src_facturx: "Factur-X data", src_epc_qr: "Payment QR",
  src_text: "Read from text: check", src_manual: "Fill in by hand",
  cancelled_doc: "This QR code says the invoice was cancelled (status A).",
  company: "Company", kind: "Type", expense: "Expense", income: "Income",
  doc_date: "Invoice date", party_tax_exp: "Supplier tax number (NIF / UID / VAT)", party_tax_inc: "Client tax number (NIF / UID / VAT)",
  lookup: "Look up", lookup_again: "Look up again",
  legal_name: "Registered name", short_name: "Name used in the file name",
  party_exp: "Supplier", party_inc: "Client",
  number: "Invoice number", total: "Total", currency: "Currency", vat: "VAT amount", category: "Category",
  paid: "Paid", note: "Note", file_name: "File name", folder: "Folder",
  file_it: "File it", discard: "Discard", discard_q: "Move this file out of the inbox? It goes to _Removed, nothing is deleted.", discard_selected: "Discard selected", discard_many_q: "Move {n} file(s) out of the inbox? They go to _Removed, nothing is deleted.", discarded_n: "discarded", tick_dups: "Tick the {n} already in the archive",
  filed_ok: "Filed", looking: "Looking up the name...",
  from_saved: "Name from your saved suppliers", from_src: "Name from",
  tax_bad: "This number fails the check digit. Look at it again.",
  dup_title: "This invoice may already be in the archive",
  dup_body: "A file with the same content or the same supplier and number is already filed:",
  dup_force: "File it anyway", cancel: "Cancel",
  arch_all_comp: "All companies", arch_all_years: "All years", arch_all_months: "All months", arch_all_kinds: "Expenses and income",
  search: "Search name, number, NIF, category", no_docs: "Nothing filed for this selection.",
  col_date: "Date", col_kind: "Type", col_party: "Supplier / client", col_number: "Number", col_total: "Total", col_cat: "Category", col_paid: "Paid",
  show_folder: "Show in folder", save_copy: "Save a copy", edit: "Edit details", history: "History", remove: "Remove",
  remove_q: "Remove this invoice from the archive? The file moves to _Removed and the record stays in the history. Nothing is deleted.",
  save: "Save", saved: "Saved", copy_saved: "Copy saved to", verify: "Check the archive",
  verify_ok: "All files are intact", verify_bad: "Files changed since filing", verify_missing: "Files missing",
  h_filed: "Filed", h_edited: "Details changed", h_removed: "Removed", h_restored: "Put back",
  exp_title: "Package for the accountant", exp_period: "Period", p_month: "Month", p_quarter: "Quarter", p_year: "Year", p_custom: "Custom",
  year: "Year", month: "Month", quarter: "Quarter", from: "From", to: "To", exp_kind: "Include",
  exp_lang: "Summary language", exp_found: "invoices in this period", exp_make: "Create zip",
  exp_done: "Zip created", exp_mail: "Email the accountant", exp_mail_note: "Your email program opens with the message ready. Attach the zip yourself: email links cannot add files.",
  exp_inside: "Inside: the PDFs in Year / Month folders, plus a summary in Excel and CSV.",
  mail_subject: "Invoices", mail_body: "Hello,\n\nAttached are the invoices for {period} ({count} documents), with a summary in Excel.\n\nBest regards,",
  set_companies: "Companies", set_add_company: "Add a company", set_company_name: "Name", set_company_short: "Folder name",
  set_company_tax: "Tax number (NIF / UID)", set_country: "Country", set_currency: "Main currency",
  set_acc_name: "Accountant", set_acc_email: "Accountant email", delete: "Delete", docs: "documents", doc1: "document",
  set_folders: "Folders", set_library: "Archive folder", set_inbox: "Inbox folder (empty: inside the archive)", set_export: "Zip files go to (empty: Downloads)",
  set_backup: "Backup folder (an external drive or another cloud)",
  set_names: "File names", set_pattern: "Pattern", set_pattern_help: "Fields: {date} {name} {number} {total} {currency} {kind} {category}",
  set_replace: "Replace / \\ : * ? \" < > | with", sp_space: "a space", sp_dash: "a hyphen", sp_under: "an underscore",
  set_split: "Separate expenses and income into sub-folders inside each month", example: "Example",
  set_online: "Name lookup", set_online_on: "Look up company names online (VIES, Swiss UID register)",
  set_nifpt: "NIF.PT API key (optional, fills gaps for Portuguese numbers that VIES does not name)",
  set_backup_t: "Backup", backup_now: "Back up now", backup_last: "Last backup", backup_never: "Never",
  backup_done: "Backup finished", files_copied: "files copied",
  backup_warn: "No recent backup. Without a second copy, a lost computer means lost invoices.", backup_warn_btn: "Back up now", backup_warn_hide: "Hide for 7 days", backup_reminder: "Remind me when there is no recent backup (red bar at the top)",
  set_check: "Archive check", set_check_help: "Each file gets a fingerprint (SHA-256) when it is filed. The check compares every file with its fingerprint.",
  set_fonts: "Fonts", set_fonts_help: "Prosto One and Catamaran are built in. Put a licensed Calibri in the fonts folder to use it in place of Carlito.",
  set_lang: "Language", set_about: "Data folder",
  setup_title: "Start by adding the company or person the invoices belong to.",
  setup_help: "Add one profile per company, for example yourself as a freelancer and your Unipessoal. The tax number lets the program sort invoices to the right profile by itself.",
  country_PT: "Portugal", country_CH: "Switzerland", country_EU: "Other EU country", country_OTHER: "Other country",
  required: "required",
  err_company: "Choose the company.", err_kind: "Choose expense or income.", err_date: "Enter a valid date.",
  err_party: "Enter the supplier or client name.", err_total: "The total is not a valid number.",
  err_company_name: "Enter the company name.", err_company_has_docs: "This company has filed invoices and cannot be deleted.",
  err_file_missing: "The file is not there any more.", err_file_locked: "The file is open in another program. Close it and try again.",
  err_copy_check: "The copy did not match the original. Nothing was filed. Try again.",
  err_not_found: "Not found.", err_folder: "That folder cannot be used. Check the path.",
  err_nothing_to_export: "There are no invoices in that period.", err_period: "The start date is after the end date.",
  err_no_backup_dir: "Choose a backup folder first.", err_backup_inside: "The backup folder cannot be inside the archive folder.",
  err_backup_failed: "The backup stopped:", err_open: "Could not open it.",
  err_tax_format: "That does not look like a tax number.", err_tax_check: "The number fails the check digit.",
  err_lookup_off: "Online lookup is switched off in Settings.", err_not_listed: "The number is not in the register.",
  err_no_name: "The register gives no name for this number. Type it once; it is saved for next time.",
  err_offline: "No internet connection. Type the name; it is saved for next time.", err_service: "The register did not answer. Type the name or try again later.",
  err_generic: "Something went wrong.",
  months: ["January","February","March","April","May","June","July","August","September","October","November","December"]
},
pt: {
  prog_in_use: "Versão em uso",
  setup_h: "Configuração", setup_intro: "Algumas escolhas antes da primeira fatura. Definem como ficam as datas, as pastas e os nomes dos ficheiros. Pode voltar a esta página nas Definições.",
  setup_lang: "Língua do programa", setup_business: "Nome da empresa ou da pessoa", setup_datefmt: "Formato da data",
  setup_datefmt_help: "Usado no ecrã e nos nomes dos ficheiros. Nos nomes dos ficheiros as barras passam a hífenes.",
  setup_month: "Pastas dos meses", setup_locked_folders: "Fixa: já há faturas arquivadas com estes nomes de pastas.",
  setup_save: "Guardar e começar", setup_again: "Abrir a configuração",
  date_ph_DMY: "DD/MM/AAAA", date_ph_MDY: "MM/DD/AAAA", date_ph_YMD: "AAAA-MM-DD", src_es_qr: "Código QR espanhol",
  add_files: "+ Adicionar ficheiros", col_file: "Ficheiro", col_new_name: "Novo nome", file_selected: "Arquivar selecionados", n_ready: "prontos a arquivar",
  need_party: "falta o nome", need_date: "falta a data", need_number: "falta o número", need_tax: "verifique o NIF",
  need_guessed: "nome lido do texto: confirme", need_cancelled: "fatura anulada", need_reading: "a ler...", discarded_one: "{f} descartada (Ctrl+Z para a recuperar)", warn_future: "data no futuro: verifique", warn_old: "data com mais de 2 anos: verifique", warn_total: "falta o total", exp_waiting: "{n} fatura(s) com data neste período ainda estão na entrada, por arquivar. Arquive-as primeiro para o período ficar completo.", try_again: "Tentar de novo", unified: "Juntou o mesmo fornecedor/cliente escrito de formas diferentes: {x}", file_this: "Arquivar esta fatura", fv_file_anyway_q: "Ainda falta verificar: {x}. Arquivar na mesma?", fv_dup_q: "Esta fatura já está no arquivo. Arquivar outra vez na mesma?", doc_type: "Tipo de documento", number_doc: "Número do documento / referência", warn_tax: "o NIF falha o dígito de controlo (pode arquivar na mesma)", dt_invoice: "Fatura", dt_invoice_receipt: "Fatura-recibo", dt_simplified: "Fatura simplificada", dt_receipt: "Recibo", dt_credit_note: "Nota de crédito", dt_debit_note: "Nota de débito", dt_sale_slip: "Talão de venda", dt_state_payment: "Pagamento ao Estado", dt_bank_transfer: "Transferência bancária", dt_direct_debit: "Débito direto", dt_bank_statement: "Extrato bancário", dt_proforma: "Orçamento / pró-forma", dt_contract: "Contrato", dt_other: "Outro documento", undo_nothing: "Nada para anular", undone: "Anulado", undo_edit: "Alteração em", undo_ticks: "Marcações", undo_filing: "Arquivo de {n} fatura(s)", undo_hint: "Ctrl+Z para anular", need_dup: "já está no arquivo", dup_sent: "já enviada ao contabilista", sent_on: "Enviada ao contabilista a {d}. A cópia da contabilidade foi retirada; a cópia do fornecedor/cliente fica guardada.", exp_unsent: "Só faturas ainda não enviadas", exp_clear: "Depois do zip: marcar como enviadas e retirá-las da pasta da contabilidade", exp_clear_help: "As pastas de fornecedores e clientes guardam todas as faturas, e uma cópia do zip fica em _archive/Sent. A pasta da contabilidade passa a ter só o que ainda falta enviar, incluindo faturas atrasadas de um mês já enviado.", exp_cleared: "{n} fatura(s) marcadas como enviadas e retiradas da pasta da contabilidade.", same_party: "Mais {n} fatura(s) de {p} na entrada", same_copy: "Dar-lhes esta categoria e pago", same_copied: "Copiado para {n} fatura(s)", same_tick: "Marcar todas", same_file: "Arquivar as {n}", same_file_q: "Arquivar agora {n} fatura(s) deste fornecedor?", same_wait: "{n} ainda precisam de verificação e ficam na entrada.", same_none_ready: "Nenhuma está pronta: preencha primeiro os campos a vermelho.", upd_install_btn: "Instalar uma atualização (ficheiro zip)", upd_folder_btn: "...ou uma pasta de atualização descompactada", upd_pick_help: "Zip: clique uma vez no ficheiro e em Abrir (não faça duplo clique para entrar nele). Pasta: escolha a pasta descompactada e clique em Carregar. Também pode arrastar qualquer um para a janela.", upd_not_update: "Não foi encontrada nenhuma atualização do Property Investor no que escolheu. Escolha o próprio zip UPDATE, ou a pasta descompactada inteira.", upd_older: "Esta atualização ({v}) é mais antiga do que o programa instalado. Nada foi alterado.", upd_same: "Esta atualização ({v}) já está em uso.", upd_failed: "Não foi possível instalar a atualização.", upd_restart_manual: "Feche e abra o programa para usar a atualização.", upd_done_t: "Atualização instalada", upd_done: "{v} está pronta. Reinicie o programa para a usar.", upd_restart: "Reiniciar agora", upd_later: "Mais tarde", upd_restarting: "A reiniciar...", back_inbox: "Voltar à entrada", zoom: "Zoom", fv_ready: "Pronta a arquivar", cat_presets: ["Eletricidade", "Água", "Gás", "Telefone e internet", "Combustível", "Portagens e estacionamento", "Restaurante", "Viagens e alojamento", "Equipamento", "Software e subscrições", "Renda", "Seguros", "Material de escritório", "Contabilidade e honorários", "Comissões bancárias", "Impostos", "Publicidade", "Serviços prestados"], src_reading: "A ler", refresh: "Atualizar", reading_count: "A ler {n} de {t}",
  already_filed: "Já está no arquivo.", file_anyway: "Arquivar mesmo assim", filed_n: "arquivadas", dup_n: "já no arquivo", err_n: "não arquivadas",
  lib_error_title: "A pasta do arquivo não pode ser usada",
  lib_error_body: "O Windows não deixou o programa escrever nesta pasta. Acontece muitas vezes quando o Acesso controlado a pastas (Segurança do Windows) protege os Documentos. Escolha outra pasta, por exemplo C:\\Property Investor, ou autorize o Property Investor na Segurança do Windows.",
  choose_folder: "Escolher outra pasta", err_upload: "Não foi possível pôr os ficheiros na entrada.", err_library: "A pasta do arquivo não pode ser usada.",
  dest_title: "Arquivado em", folder_lang_label: "Língua dos nomes das pastas", folder_lang_help: "Fica fixa no primeiro arquivo, para as pastas existentes nunca mudarem.",
  select_all: "Selecionar tudo", inbox_hint: "Cada ficheiro é lido individualmente. Corrija os campos a vermelho e arquive tudo de uma vez.",
  prog_location: "Pasta do programa", install_btn: "Instalar neste computador",
  install_q: "Copiar o programa para a pasta de programas deste computador, com atalhos no ambiente de trabalho e no menu Iniciar? Depois reabre a partir daí. Os documentos e definições ficam guardados.",
  install_done: "Instalado. O programa reabre a partir do novo local.", err_install: "A instalação não funcionou:", err_install_windows: "A instalação só é necessária no Windows.",
  set_program: "Programa", prog_build: "Compilação instalada", open_update: "Abrir a pasta update",
  prog_update_active: "Atualização em uso, compilada em", prog_update_none: "Nenhuma atualização instalada.",
  prog_update_old: "Os ficheiros da pasta update são mais antigos do que este programa e são ignorados. Pode apagá-los.",
  prog_update_broken: "Não foi possível carregar a atualização, por isso estão em uso os ficheiros originais. Substitua ou apague os ficheiros da atualização.",
  prog_update_nobuild: "A pasta update tem ficheiros do programa mas não tem BUILD.txt, por isso são ignorados. Descompacte a atualização completa outra vez.",
  prog_update_help: "Para instalar uma atualização: feche o programa, descompacte PropertyInvestor-update.zip na pasta update (substitua os ficheiros) e abra o programa. Descarregar o programa completo de novo também funciona sempre.",
  by: "by Eiger Visuals",
  tab_inbox: "Entrada", tab_archive: "Arquivo", tab_export: "Exportar", tab_settings: "Definições",
  drop_title: "Largue aqui PDFs ou digitalizações",
  drop_sub: "ou guarde-os a partir da aplicação do scanner na pasta de entrada:",
  open_folder: "Abrir pasta", choose: "Escolher", open: "Abrir",
  inbox_empty: "A entrada está vazia. Os ficheiros novos aparecem aqui sozinhos.",
  pick_file: "Escolha um ficheiro à esquerda para o verificar e arquivar.",
  src_at_qr: "Código QR da AT", src_swiss_qr: "QR-fatura suíça", src_facturx: "Dados Factur-X", src_epc_qr: "QR de pagamento",
  src_text: "Lido do texto: confirme", src_manual: "Preencher à mão",
  cancelled_doc: "O código QR indica que esta fatura foi anulada (estado A).",
  company: "Empresa", kind: "Tipo", expense: "Despesa", income: "Receita",
  doc_date: "Data da fatura", party_tax_exp: "NIF do fornecedor (NIF / UID / IVA)", party_tax_inc: "NIF do cliente (NIF / UID / IVA)",
  lookup: "Procurar", lookup_again: "Procurar de novo",
  legal_name: "Nome registado", short_name: "Nome usado no nome do ficheiro",
  party_exp: "Fornecedor", party_inc: "Cliente",
  number: "Número da fatura", total: "Total", currency: "Moeda", vat: "Valor do IVA", category: "Categoria",
  paid: "Pago", note: "Nota", file_name: "Nome do ficheiro", folder: "Pasta",
  file_it: "Arquivar", discard: "Descartar", discard_q: "Retirar este ficheiro da entrada? Vai para _Removed, nada é apagado.", discard_selected: "Descartar selecionadas", discard_many_q: "Retirar {n} ficheiro(s) da entrada? Vão para _Removed, nada é apagado.", discarded_n: "descartadas", tick_dups: "Marcar as {n} que já estão no arquivo",
  filed_ok: "Arquivado", looking: "A procurar o nome...",
  from_saved: "Nome dos seus fornecedores guardados", from_src: "Nome obtido de",
  tax_bad: "Este número falha o dígito de controlo. Verifique-o.",
  dup_title: "Esta fatura pode já estar no arquivo",
  dup_body: "Já existe um ficheiro com o mesmo conteúdo, ou com o mesmo fornecedor e número:",
  dup_force: "Arquivar mesmo assim", cancel: "Cancelar",
  arch_all_comp: "Todas as empresas", arch_all_years: "Todos os anos", arch_all_months: "Todos os meses", arch_all_kinds: "Despesas e receitas",
  search: "Procurar nome, número, NIF, categoria", no_docs: "Nada arquivado para esta seleção.",
  col_date: "Data", col_kind: "Tipo", col_party: "Fornecedor / cliente", col_number: "Número", col_total: "Total", col_cat: "Categoria", col_paid: "Pago",
  show_folder: "Mostrar na pasta", save_copy: "Guardar uma cópia", edit: "Editar dados", history: "Histórico", remove: "Retirar",
  remove_q: "Retirar esta fatura do arquivo? O ficheiro vai para _Removed e o registo fica no histórico. Nada é apagado.",
  save: "Guardar", saved: "Guardado", copy_saved: "Cópia guardada em", verify: "Verificar o arquivo",
  verify_ok: "Todos os ficheiros estão intactos", verify_bad: "Ficheiros alterados depois de arquivados", verify_missing: "Ficheiros em falta",
  h_filed: "Arquivado", h_edited: "Dados alterados", h_removed: "Retirado", h_restored: "Reposto",
  exp_title: "Pacote para o contabilista", exp_period: "Período", p_month: "Mês", p_quarter: "Trimestre", p_year: "Ano", p_custom: "Personalizado",
  year: "Ano", month: "Mês", quarter: "Trimestre", from: "De", to: "Até", exp_kind: "Incluir",
  exp_lang: "Língua do resumo", exp_found: "faturas neste período", exp_make: "Criar zip",
  exp_done: "Zip criado", exp_mail: "Enviar email ao contabilista", exp_mail_note: "O seu programa de email abre com a mensagem pronta. Anexe o zip à mão: os links de email não conseguem juntar ficheiros.",
  exp_inside: "Contém: os PDFs em pastas Ano / Mês, e um resumo em Excel e CSV.",
  mail_subject: "Faturas", mail_body: "Olá,\n\nSeguem em anexo as faturas de {period} ({count} documentos), com um resumo em Excel.\n\nCumprimentos,",
  set_companies: "Empresas", set_add_company: "Adicionar empresa", set_company_name: "Nome", set_company_short: "Nome da pasta",
  set_company_tax: "NIF / UID", set_country: "País", set_currency: "Moeda principal",
  set_acc_name: "Contabilista", set_acc_email: "Email do contabilista", delete: "Apagar", docs: "documentos", doc1: "documento",
  set_folders: "Pastas", set_library: "Pasta do arquivo", set_inbox: "Pasta de entrada (vazio: dentro do arquivo)", set_export: "Os zips vão para (vazio: Transferências)",
  set_backup: "Pasta de cópia de segurança (disco externo ou outra cloud)",
  set_names: "Nomes dos ficheiros", set_pattern: "Modelo", set_pattern_help: "Campos: {date} {name} {number} {total} {currency} {kind} {category}",
  set_replace: "Substituir / \\ : * ? \" < > | por", sp_space: "um espaço", sp_dash: "um hífen", sp_under: "um traço baixo",
  set_split: "Separar despesas e receitas em subpastas dentro de cada mês", example: "Exemplo",
  set_online: "Procura do nome", set_online_on: "Procurar nomes de empresas online (VIES, registo UID suíço)",
  set_nifpt: "Chave API NIF.PT (opcional, completa os NIF portugueses a que o VIES não dá nome)",
  set_backup_t: "Cópia de segurança", backup_now: "Fazer cópia agora", backup_last: "Última cópia", backup_never: "Nunca",
  backup_done: "Cópia concluída", files_copied: "ficheiros copiados",
  backup_warn: "Sem cópia de segurança recente. Sem uma segunda cópia, um computador perdido significa faturas perdidas.", backup_warn_btn: "Fazer cópia agora", backup_warn_hide: "Esconder durante 7 dias", backup_reminder: "Avisar quando não há cópia de segurança recente (barra vermelha no topo)",
  set_check: "Verificação do arquivo", set_check_help: "Cada ficheiro recebe uma impressão digital (SHA-256) ao ser arquivado. A verificação compara cada ficheiro com a sua impressão digital.",
  set_fonts: "Tipos de letra", set_fonts_help: "Prosto One e Catamaran vêm incluídos. Coloque um Calibri licenciado na pasta fonts para o usar em vez do Carlito.",
  set_lang: "Língua", set_about: "Pasta de dados",
  setup_title: "Comece por adicionar a empresa ou a pessoa a quem pertencem as faturas.",
  setup_help: "Crie um perfil por empresa, por exemplo o seu como trabalhador independente e o da Unipessoal. Com o NIF, o programa atribui cada fatura ao perfil certo sozinho.",
  country_PT: "Portugal", country_CH: "Suíça", country_EU: "Outro país da UE", country_OTHER: "Outro país",
  required: "obrigatório",
  err_company: "Escolha a empresa.", err_kind: "Escolha despesa ou receita.", err_date: "Indique uma data válida.",
  err_party: "Indique o nome do fornecedor ou cliente.", err_total: "O total não é um número válido.",
  err_company_name: "Indique o nome da empresa.", err_company_has_docs: "Esta empresa tem faturas arquivadas e não pode ser apagada.",
  err_file_missing: "O ficheiro já não está lá.", err_file_locked: "O ficheiro está aberto noutro programa. Feche-o e tente de novo.",
  err_copy_check: "A cópia não corresponde ao original. Nada foi arquivado. Tente de novo.",
  err_not_found: "Não encontrado.", err_folder: "Essa pasta não pode ser usada. Verifique o caminho.",
  err_nothing_to_export: "Não há faturas nesse período.", err_period: "A data de início é posterior à data de fim.",
  err_no_backup_dir: "Escolha primeiro uma pasta de cópia de segurança.", err_backup_inside: "A pasta de cópia não pode ficar dentro da pasta do arquivo.",
  err_backup_failed: "A cópia parou:", err_open: "Não foi possível abrir.",
  err_tax_format: "Isto não parece um NIF.", err_tax_check: "O número falha o dígito de controlo.",
  err_lookup_off: "A procura online está desligada nas Definições.", err_not_listed: "O número não consta do registo.",
  err_no_name: "O registo não dá nome para este número. Escreva-o uma vez; fica guardado.",
  err_offline: "Sem ligação à internet. Escreva o nome; fica guardado.", err_service: "O registo não respondeu. Escreva o nome ou tente mais tarde.",
  err_generic: "Algo correu mal.",
  months: ["janeiro","fevereiro","março","abril","maio","junho","julho","agosto","setembro","outubro","novembro","dezembro"]
},
fr: {
  prog_in_use: "Version utilisée",
  setup_h: "Configuration", setup_intro: "Quelques choix avant la première facture. Ils décident de l'apparence des dates, des dossiers et des noms de fichiers. Vous pouvez rouvrir cette page depuis les Réglages.",
  setup_lang: "Langue du programme", setup_business: "Nom de la société ou de la personne", setup_datefmt: "Format de date",
  setup_datefmt_help: "Utilisé à l'écran et dans les noms de fichiers. Dans les noms de fichiers, les barres deviennent des tirets.",
  setup_month: "Dossiers des mois", setup_locked_folders: "Fixé : des factures sont déjà classées avec ces noms de dossiers.",
  setup_save: "Enregistrer et commencer", setup_again: "Rouvrir la configuration",
  date_ph_DMY: "JJ/MM/AAAA", date_ph_MDY: "MM/JJ/AAAA", date_ph_YMD: "AAAA-MM-JJ", src_es_qr: "Code QR espagnol",
  add_files: "+ Ajouter des fichiers", col_file: "Fichier", col_new_name: "Nouveau nom", file_selected: "Classer la sélection", n_ready: "prêtes à classer",
  need_party: "nom manquant", need_date: "date manquante", need_number: "numéro manquant", need_tax: "vérifiez le n° fiscal",
  need_guessed: "nom lu dans le texte : à vérifier", need_cancelled: "facture annulée", need_reading: "lecture...", discarded_one: "{f} écartée (Ctrl+Z pour la récupérer)", warn_future: "date dans le futur : à vérifier", warn_old: "date de plus de 2 ans : à vérifier", warn_total: "total manquant", exp_waiting: "{n} facture(s) datée(s) de cette période sont encore dans la boîte de réception, non classées. Classez-les d'abord pour que la période soit complète.", try_again: "Réessayer", unified: "Fusion du même fournisseur/client écrit de façons différentes : {x}", file_this: "Classer cette facture", fv_file_anyway_q: "Il reste à vérifier : {x}. Classer quand même ?", fv_dup_q: "Cette facture est déjà dans l'archive. La classer encore une fois ?", doc_type: "Type de document", number_doc: "N° de document / référence", warn_tax: "le n° fiscal ne passe pas le contrôle (vous pouvez quand même classer)", dt_invoice: "Facture", dt_invoice_receipt: "Facture-reçu", dt_simplified: "Facture simplifiée", dt_receipt: "Reçu", dt_credit_note: "Note de crédit", dt_debit_note: "Note de débit", dt_sale_slip: "Ticket de caisse", dt_state_payment: "Paiement à l'État", dt_bank_transfer: "Virement bancaire", dt_direct_debit: "Prélèvement", dt_bank_statement: "Relevé bancaire", dt_proforma: "Devis / pro forma", dt_contract: "Contrat", dt_other: "Autre document", undo_nothing: "Rien à annuler", undone: "Annulé", undo_edit: "Modification de", undo_ticks: "Coches", undo_filing: "Classement de {n} facture(s)", undo_hint: "Ctrl+Z pour annuler", need_dup: "déjà dans l'archive", dup_sent: "déjà envoyée au comptable", sent_on: "Envoyée au comptable le {d}. La copie comptable a été retirée ; la copie fournisseur/client est conservée.", exp_unsent: "Seulement les factures pas encore envoyées", exp_clear: "Après le zip : les marquer comme envoyées et les retirer du dossier comptable", exp_clear_help: "Les dossiers fournisseurs et clients gardent toutes les factures, et une copie du zip reste dans _archive/Sent. Le dossier comptable ne contient alors que ce qui reste à envoyer, y compris les factures en retard d'un mois déjà envoyé.", exp_cleared: "{n} facture(s) marquée(s) comme envoyée(s) et retirée(s) du dossier comptable.", same_party: "Encore {n} facture(s) de {p} dans la boîte de réception", same_copy: "Leur donner cette catégorie et payé", same_copied: "Copié sur {n} facture(s)", same_tick: "Tout cocher", same_file: "Classer les {n}", same_file_q: "Classer maintenant {n} facture(s) de ce fournisseur ?", same_wait: "{n} doivent encore être vérifiées et restent dans la boîte.", same_none_ready: "Aucune n'est prête : remplissez d'abord les champs en rouge.", upd_install_btn: "Installer une mise à jour (fichier zip)", upd_folder_btn: "...ou un dossier de mise à jour décompressé", upd_pick_help: "Zip : cliquez une fois sur le fichier puis Ouvrir (ne double-cliquez pas pour entrer dedans). Dossier : choisissez le dossier décompressé puis Charger. Vous pouvez aussi glisser l'un ou l'autre sur la fenêtre.", upd_not_update: "Ce fichier n'est pas une mise à jour d'Property Investor (prenez le fichier avec UPDATE dans le nom)", upd_older: "Cette mise à jour ({v}) est plus ancienne que le programme installé. Rien n'a été modifié.", upd_same: "Cette mise à jour ({v}) est déjà utilisée.", upd_failed: "La mise à jour n'a pas pu être installée.", upd_restart_manual: "Fermez et rouvrez le programme pour utiliser la mise à jour.", upd_done_t: "Mise à jour installée", upd_done: "{v} est prête. Redémarrez le programme pour l'utiliser.", upd_restart: "Redémarrer maintenant", upd_later: "Plus tard", upd_restarting: "Redémarrage...", back_inbox: "Retour à la boîte de réception", zoom: "Zoom", fv_ready: "Prête à classer", cat_presets: ["Électricité", "Eau", "Gaz", "Téléphone et internet", "Carburant", "Péages et parking", "Restaurant", "Voyages et hébergement", "Matériel", "Logiciels et abonnements", "Loyer", "Assurances", "Fournitures de bureau", "Fiduciaire et honoraires", "Frais bancaires", "Impôts", "Publicité", "Prestations vendues"], src_reading: "Lecture", refresh: "Actualiser", reading_count: "Lecture {n} sur {t}",
  already_filed: "Déjà dans l'archive.", file_anyway: "Classer quand même", filed_n: "classées", dup_n: "déjà dans l'archive", err_n: "non classées",
  lib_error_title: "Le dossier de l'archive ne peut pas être utilisé",
  lib_error_body: "Windows n'a pas laissé le programme écrire dans ce dossier. Cela arrive souvent quand l'Accès contrôlé aux dossiers (Sécurité Windows) protège Documents. Choisissez un autre dossier, par exemple C:\\Property Investor, ou autorisez Property Investor dans la Sécurité Windows.",
  choose_folder: "Choisir un autre dossier", err_upload: "Les fichiers n'ont pas pu être ajoutés à la réception.", err_library: "Le dossier de l'archive ne peut pas être utilisé.",
  dest_title: "Classé dans", folder_lang_label: "Langue des noms de dossiers", folder_lang_help: "Fixée au premier classement, pour que les dossiers existants ne bougent jamais.",
  select_all: "Tout sélectionner", inbox_hint: "Chaque fichier est lu séparément. Corrigez les champs en rouge, puis classez tout d'un coup.",
  prog_location: "Dossier du programme", install_btn: "Installer sur cet ordinateur",
  install_q: "Copier le programme dans le dossier des programmes de cet ordinateur, avec des raccourcis sur le bureau et dans le menu Démarrer ? Il se rouvre ensuite depuis là. Vos documents et réglages sont conservés.",
  install_done: "Installé. Le programme se rouvre depuis son nouvel emplacement.", err_install: "L'installation n'a pas fonctionné :", err_install_windows: "L'installation n'est nécessaire que sous Windows.",
  set_program: "Programme", prog_build: "Version installée", open_update: "Ouvrir le dossier update",
  prog_update_active: "Mise à jour active, compilée le", prog_update_none: "Aucune mise à jour installée.",
  prog_update_old: "Les fichiers du dossier update sont plus anciens que ce programme et sont ignorés. Vous pouvez les supprimer.",
  prog_update_broken: "La mise à jour n'a pas pu être chargée, les fichiers d'origine sont utilisés. Remplacez ou supprimez les fichiers de la mise à jour.",
  prog_update_nobuild: "Le dossier update contient des fichiers du programme mais pas de BUILD.txt, ils sont donc ignorés. Décompressez à nouveau la mise à jour complète.",
  prog_update_help: "Pour installer une mise à jour : fermez le programme, décompressez PropertyInvestor-update.zip dans le dossier update (remplacez les fichiers), puis ouvrez le programme. Retélécharger le programme complet fonctionne toujours aussi.",
  by: "by Eiger Visuals",
  tab_inbox: "Réception", tab_archive: "Archive", tab_export: "Exporter", tab_settings: "Réglages",
  drop_title: "Déposez ici des PDF ou des scans",
  drop_sub: "ou enregistrez-les depuis l'application du scanner dans le dossier de réception :",
  open_folder: "Ouvrir le dossier", choose: "Choisir", open: "Ouvrir",
  inbox_empty: "La réception est vide. Les nouveaux fichiers apparaissent ici tout seuls.",
  pick_file: "Choisissez un fichier à gauche pour le contrôler et le classer.",
  src_at_qr: "Code QR AT", src_swiss_qr: "QR-facture suisse", src_facturx: "Données Factur-X", src_epc_qr: "QR de paiement",
  src_text: "Lu dans le texte : à vérifier", src_manual: "À remplir à la main",
  cancelled_doc: "Le code QR indique que cette facture a été annulée (statut A).",
  company: "Société", kind: "Type", expense: "Dépense", income: "Recette",
  doc_date: "Date de la facture", party_tax_exp: "N° fiscal du fournisseur (NIF / IDE / TVA)", party_tax_inc: "N° fiscal du client (NIF / IDE / TVA)",
  lookup: "Rechercher", lookup_again: "Rechercher à nouveau",
  legal_name: "Raison sociale", short_name: "Nom utilisé dans le nom du fichier",
  party_exp: "Fournisseur", party_inc: "Client",
  number: "N° de facture", total: "Total", currency: "Devise", vat: "Montant TVA", category: "Catégorie",
  paid: "Payé", note: "Note", file_name: "Nom du fichier", folder: "Dossier",
  file_it: "Classer", discard: "Écarter", discard_q: "Sortir ce fichier de la réception ? Il va dans _Removed, rien n'est effacé.", discard_selected: "Écarter la sélection", discard_many_q: "Sortir {n} fichier(s) de la réception ? Ils vont dans _Removed, rien n'est effacé.", discarded_n: "écartées", tick_dups: "Cocher les {n} déjà dans l'archive",
  filed_ok: "Classé", looking: "Recherche du nom...",
  from_saved: "Nom tiré de vos fournisseurs enregistrés", from_src: "Nom tiré de",
  tax_bad: "Ce numéro ne passe pas le contrôle. Vérifiez-le.",
  dup_title: "Cette facture est peut-être déjà archivée",
  dup_body: "Un fichier au contenu identique, ou du même fournisseur avec le même numéro, est déjà classé :",
  dup_force: "Classer quand même", cancel: "Annuler",
  arch_all_comp: "Toutes les sociétés", arch_all_years: "Toutes les années", arch_all_months: "Tous les mois", arch_all_kinds: "Dépenses et recettes",
  search: "Chercher nom, numéro, n° fiscal, catégorie", no_docs: "Rien de classé pour cette sélection.",
  col_date: "Date", col_kind: "Type", col_party: "Fournisseur / client", col_number: "Numéro", col_total: "Total", col_cat: "Catégorie", col_paid: "Payé",
  show_folder: "Afficher dans le dossier", save_copy: "Enregistrer une copie", edit: "Modifier", history: "Historique", remove: "Retirer",
  remove_q: "Retirer cette facture de l'archive ? Le fichier va dans _Removed et l'historique est conservé. Rien n'est effacé.",
  save: "Enregistrer", saved: "Enregistré", copy_saved: "Copie enregistrée dans", verify: "Contrôler l'archive",
  verify_ok: "Tous les fichiers sont intacts", verify_bad: "Fichiers modifiés depuis le classement", verify_missing: "Fichiers manquants",
  h_filed: "Classé", h_edited: "Données modifiées", h_removed: "Retiré", h_restored: "Remis en place",
  exp_title: "Paquet pour la fiduciaire", exp_period: "Période", p_month: "Mois", p_quarter: "Trimestre", p_year: "Année", p_custom: "Libre",
  year: "Année", month: "Mois", quarter: "Trimestre", from: "Du", to: "Au", exp_kind: "Inclure",
  exp_lang: "Langue du résumé", exp_found: "factures sur cette période", exp_make: "Créer le zip",
  exp_done: "Zip créé", exp_mail: "Écrire à la fiduciaire", exp_mail_note: "Votre messagerie s'ouvre avec le message prêt. Joignez le zip vous-même : un lien e-mail ne peut pas ajouter de fichier.",
  exp_inside: "Contenu : les PDF dans des dossiers Année / Mois, avec un résumé Excel et CSV.",
  mail_subject: "Factures", mail_body: "Bonjour,\n\nVous trouverez en pièce jointe les factures de {period} ({count} documents), avec un résumé Excel.\n\nMeilleures salutations,",
  set_companies: "Sociétés", set_add_company: "Ajouter une société", set_company_name: "Nom", set_company_short: "Nom du dossier",
  set_company_tax: "N° fiscal (NIF / IDE)", set_country: "Pays", set_currency: "Devise principale",
  set_acc_name: "Fiduciaire", set_acc_email: "E-mail de la fiduciaire", delete: "Supprimer", docs: "documents", doc1: "document",
  set_folders: "Dossiers", set_library: "Dossier de l'archive", set_inbox: "Dossier de réception (vide : dans l'archive)", set_export: "Les zips vont dans (vide : Téléchargements)",
  set_backup: "Dossier de sauvegarde (disque externe ou autre cloud)",
  set_names: "Noms des fichiers", set_pattern: "Modèle", set_pattern_help: "Champs : {date} {name} {number} {total} {currency} {kind} {category}",
  set_replace: "Remplacer / \\ : * ? \" < > | par", sp_space: "une espace", sp_dash: "un tiret", sp_under: "un tiret bas",
  set_split: "Séparer dépenses et recettes en sous-dossiers dans chaque mois", example: "Exemple",
  set_online: "Recherche du nom", set_online_on: "Rechercher les raisons sociales en ligne (VIES, registre IDE suisse)",
  set_nifpt: "Clé API NIF.PT (facultative, complète les NIF portugais que le VIES ne nomme pas)",
  set_backup_t: "Sauvegarde", backup_now: "Sauvegarder maintenant", backup_last: "Dernière sauvegarde", backup_never: "Jamais",
  backup_done: "Sauvegarde terminée", files_copied: "fichiers copiés",
  backup_warn: "Pas de sauvegarde récente. Sans deuxième copie, un ordinateur perdu signifie des factures perdues.", backup_warn_btn: "Sauvegarder maintenant", backup_warn_hide: "Masquer pendant 7 jours", backup_reminder: "M'avertir quand il n'y a pas de sauvegarde récente (barre rouge en haut)",
  set_check: "Contrôle de l'archive", set_check_help: "Chaque fichier reçoit une empreinte (SHA-256) au moment du classement. Le contrôle compare chaque fichier avec son empreinte.",
  set_fonts: "Polices", set_fonts_help: "Prosto One et Catamaran sont incluses. Placez une Calibri sous licence dans le dossier fonts pour remplacer Carlito.",
  set_lang: "Langue", set_about: "Dossier des données",
  setup_title: "Commencez par ajouter la société ou la personne à qui appartiennent les factures.",
  setup_help: "Créez un profil par société, par exemple vous en indépendant et votre Unipessoal. Avec le n° fiscal, le programme range chaque facture dans le bon profil tout seul.",
  country_PT: "Portugal", country_CH: "Suisse", country_EU: "Autre pays de l'UE", country_OTHER: "Autre pays",
  required: "obligatoire",
  err_company: "Choisissez la société.", err_kind: "Choisissez dépense ou recette.", err_date: "Indiquez une date valable.",
  err_party: "Indiquez le nom du fournisseur ou du client.", err_total: "Le total n'est pas un nombre valable.",
  err_company_name: "Indiquez le nom de la société.", err_company_has_docs: "Cette société a des factures classées et ne peut pas être supprimée.",
  err_file_missing: "Le fichier n'est plus là.", err_file_locked: "Le fichier est ouvert dans un autre programme. Fermez-le et réessayez.",
  err_copy_check: "La copie ne correspond pas à l'original. Rien n'a été classé. Réessayez.",
  err_not_found: "Introuvable.", err_folder: "Ce dossier ne peut pas être utilisé. Vérifiez le chemin.",
  err_nothing_to_export: "Aucune facture sur cette période.", err_period: "La date de début est après la date de fin.",
  err_no_backup_dir: "Choisissez d'abord un dossier de sauvegarde.", err_backup_inside: "Le dossier de sauvegarde ne peut pas être dans le dossier de l'archive.",
  err_backup_failed: "La sauvegarde s'est arrêtée :", err_open: "Impossible d'ouvrir.",
  err_tax_format: "Cela ne ressemble pas à un n° fiscal.", err_tax_check: "Le numéro ne passe pas le contrôle.",
  err_lookup_off: "La recherche en ligne est désactivée dans les Réglages.", err_not_listed: "Ce numéro n'est pas au registre.",
  err_no_name: "Le registre ne donne pas de nom pour ce numéro. Tapez-le une fois, il est enregistré.",
  err_offline: "Pas de connexion internet. Tapez le nom, il est enregistré.", err_service: "Le registre n'a pas répondu. Tapez le nom ou réessayez plus tard.",
  err_generic: "Une erreur s'est produite.",
  months: ["janvier","février","mars","avril","mai","juin","juillet","août","septembre","octobre","novembre","décembre"]
},
es: {
  prog_in_use: "Versión en uso",
  setup_h: "Configuración", setup_intro: "Unas elecciones antes de la primera factura. Deciden cómo se ven las fechas, las carpetas y los nombres de archivo. Puede volver a esta página desde Ajustes.",
  setup_lang: "Idioma del programa", setup_business: "Nombre de la empresa o de la persona", setup_datefmt: "Formato de fecha",
  setup_datefmt_help: "Se usa en pantalla y en los nombres de archivo. En los nombres de archivo las barras pasan a ser guiones.",
  setup_month: "Carpetas de los meses", setup_locked_folders: "Fijo: ya hay facturas archivadas con estos nombres de carpeta.",
  setup_save: "Guardar y empezar", setup_again: "Abrir la configuración",
  date_ph_DMY: "DD/MM/AAAA", date_ph_MDY: "MM/DD/AAAA", date_ph_YMD: "AAAA-MM-DD", src_es_qr: "Código QR español",
  add_files: "+ Añadir archivos", col_file: "Archivo", col_new_name: "Nombre nuevo", file_selected: "Archivar seleccionados", n_ready: "listos para archivar",
  need_party: "falta el nombre", need_date: "falta la fecha", need_number: "falta el número", need_tax: "revise el NIF",
  need_guessed: "nombre leído del texto: revíselo", need_cancelled: "factura anulada", need_reading: "leyendo...", discarded_one: "{f} descartada (Ctrl+Z para recuperarla)", warn_future: "fecha en el futuro: revísela", warn_old: "fecha de hace más de 2 años: revísela", warn_total: "falta el total", exp_waiting: "{n} factura(s) con fecha de este periodo siguen en la entrada, sin archivar. Archívelas primero para que el periodo esté completo.", try_again: "Reintentar", unified: "Se unió el mismo proveedor/cliente escrito de formas distintas: {x}", file_this: "Archivar esta factura", fv_file_anyway_q: "Aún falta revisar: {x}. ¿Archivar igualmente?", fv_dup_q: "Esta factura ya está en el archivo. ¿Archivarla otra vez igualmente?", doc_type: "Tipo de documento", number_doc: "Número de documento / referencia", warn_tax: "el NIF no pasa el dígito de control (puede archivarlo igualmente)", dt_invoice: "Factura", dt_invoice_receipt: "Factura-recibo", dt_simplified: "Factura simplificada", dt_receipt: "Recibo", dt_credit_note: "Nota de crédito", dt_debit_note: "Nota de débito", dt_sale_slip: "Tique de venta", dt_state_payment: "Pago a Hacienda / Estado", dt_bank_transfer: "Transferencia bancaria", dt_direct_debit: "Domiciliación", dt_bank_statement: "Extracto bancario", dt_proforma: "Presupuesto / proforma", dt_contract: "Contrato", dt_other: "Otro documento", undo_nothing: "Nada que deshacer", undone: "Deshecho", undo_edit: "Cambio en", undo_ticks: "Marcas", undo_filing: "Archivo de {n} factura(s)", undo_hint: "Ctrl+Z para deshacer", need_dup: "ya está en el archivo", dup_sent: "ya enviada al gestor", sent_on: "Enviada al gestor el {d}. Se retiró la copia de contabilidad; la copia del proveedor/cliente se conserva.", exp_unsent: "Solo facturas aún no enviadas", exp_clear: "Después del zip: marcarlas como enviadas y retirarlas de la carpeta de contabilidad", exp_clear_help: "Las carpetas de proveedores y clientes guardan todas las facturas, y una copia del zip queda en _archive/Sent. La carpeta de contabilidad solo tiene entonces lo que falta enviar, incluidas facturas atrasadas de un mes ya enviado.", exp_cleared: "{n} factura(s) marcadas como enviadas y retiradas de la carpeta de contabilidad.", same_party: "{n} factura(s) más de {p} en la entrada", same_copy: "Darles esta categoría y pagado", same_copied: "Copiado en {n} factura(s)", same_tick: "Marcarlas todas", same_file: "Archivar las {n}", same_file_q: "¿Archivar ahora {n} factura(s) de este proveedor?", same_wait: "{n} todavía necesitan revisión y se quedan en la entrada.", same_none_ready: "Ninguna está lista: rellene primero los campos en rojo.", upd_install_btn: "Instalar una actualización (archivo zip)", upd_folder_btn: "...o una carpeta de actualización descomprimida", upd_pick_help: "Zip: haga clic una vez en el archivo y en Abrir (no haga doble clic para entrar). Carpeta: elija la carpeta descomprimida y pulse Subir. También puede arrastrar cualquiera de los dos a la ventana.", upd_not_update: "No se encontró ninguna actualización de Property Investor en lo elegido. Elija el propio zip UPDATE, o la carpeta descomprimida entera.", upd_older: "Esta actualización ({v}) es más antigua que el programa instalado. No se cambió nada.", upd_same: "Esta actualización ({v}) ya está en uso.", upd_failed: "No se pudo instalar la actualización.", upd_restart_manual: "Cierre y abra el programa para usar la actualización.", upd_done_t: "Actualización instalada", upd_done: "{v} está lista. Reinicie el programa para usarla.", upd_restart: "Reiniciar ahora", upd_later: "Más tarde", upd_restarting: "Reiniciando...", back_inbox: "Volver a la entrada", zoom: "Zoom", fv_ready: "Lista para archivar", cat_presets: ["Electricidad", "Agua", "Gas", "Teléfono e internet", "Combustible", "Peajes y aparcamiento", "Restaurante", "Viajes y alojamiento", "Equipamiento", "Software y suscripciones", "Alquiler", "Seguros", "Material de oficina", "Gestoría y honorarios", "Comisiones bancarias", "Impuestos", "Publicidad", "Servicios vendidos"], src_reading: "Leyendo", refresh: "Actualizar", reading_count: "Leyendo {n} de {t}",
  already_filed: "Ya está en el archivo.", file_anyway: "Archivar igualmente", filed_n: "archivadas", dup_n: "ya en el archivo", err_n: "no archivadas",
  lib_error_title: "No se puede usar la carpeta del archivo",
  lib_error_body: "Windows no dejó que el programa escribiera en esta carpeta. Suele pasar cuando el Acceso controlado a carpetas (Seguridad de Windows) protege Documentos. Elija otra carpeta, por ejemplo C:\\Property Investor, o permita Property Investor en Seguridad de Windows.",
  choose_folder: "Elegir otra carpeta", err_upload: "No se pudieron añadir los archivos a la entrada.", err_library: "No se puede usar la carpeta del archivo.",
  dest_title: "Se archiva en", folder_lang_label: "Idioma de los nombres de carpeta", folder_lang_help: "Queda fijo al primer archivado, para que las carpetas existentes nunca se muevan.",
  select_all: "Seleccionar todo", inbox_hint: "Cada archivo se lee por separado. Corrija los campos en rojo y archívelos todos de una vez.",
  prog_location: "Carpeta del programa", install_btn: "Instalar en este ordenador",
  install_q: "¿Copiar el programa a la carpeta de programas de este ordenador, con accesos directos en el escritorio y en el menú Inicio? Después se vuelve a abrir desde allí. Los documentos y ajustes se conservan.",
  install_done: "Instalado. El programa se vuelve a abrir desde su nuevo lugar.", err_install: "La instalación no ha funcionado:", err_install_windows: "La instalación solo hace falta en Windows.",
  set_program: "Programa", prog_build: "Compilación instalada", open_update: "Abrir la carpeta update",
  prog_update_active: "Actualización en uso, compilada el", prog_update_none: "No hay ninguna actualización instalada.",
  prog_update_old: "Los archivos de la carpeta update son más antiguos que este programa y se ignoran. Puede borrarlos.",
  prog_update_broken: "No se pudo cargar la actualización, así que se usan los archivos originales. Sustituya o borre los archivos de la actualización.",
  prog_update_nobuild: "La carpeta update tiene archivos del programa pero no BUILD.txt, así que se ignoran. Descomprima de nuevo la actualización completa.",
  prog_update_help: "Para instalar una actualización: cierre el programa, descomprima PropertyInvestor-update.zip en la carpeta update (sustituya los archivos) y abra el programa. Descargar de nuevo el programa completo también funciona siempre.",
  by: "by Eiger Visuals",
  tab_inbox: "Entrada", tab_archive: "Archivo", tab_export: "Exportar", tab_settings: "Ajustes",
  drop_title: "Suelte aquí PDF o escaneos",
  drop_sub: "o guárdelos desde la aplicación del escáner en la carpeta de entrada:",
  open_folder: "Abrir carpeta", choose: "Elegir", open: "Abrir",
  inbox_empty: "La entrada está vacía. Los archivos nuevos aparecen aquí solos.",
  pick_file: "Elija un archivo a la izquierda para revisarlo y archivarlo.",
  src_at_qr: "Código QR de la AT", src_swiss_qr: "QR-factura suiza", src_facturx: "Datos Factur-X", src_epc_qr: "QR de pago",
  src_text: "Leído del texto: revisar", src_manual: "Rellenar a mano",
  cancelled_doc: "El código QR indica que esta factura fue anulada (estado A).",
  company: "Empresa", kind: "Tipo", expense: "Gasto", income: "Ingreso",
  doc_date: "Fecha de la factura", party_tax_exp: "NIF del proveedor (NIF / UID / IVA)", party_tax_inc: "NIF del cliente (NIF / UID / IVA)",
  lookup: "Buscar", lookup_again: "Buscar de nuevo",
  legal_name: "Razón social", short_name: "Nombre usado en el nombre del archivo",
  party_exp: "Proveedor", party_inc: "Cliente",
  number: "Número de factura", total: "Total", currency: "Moneda", vat: "Importe del IVA", category: "Categoría",
  paid: "Pagado", note: "Nota", file_name: "Nombre del archivo", folder: "Carpeta",
  file_it: "Archivar", discard: "Descartar", discard_q: "¿Sacar este archivo de la entrada? Va a _Removed, no se borra nada.", discard_selected: "Descartar seleccionadas", discard_many_q: "¿Sacar {n} archivo(s) de la entrada? Van a _Removed, no se borra nada.", discarded_n: "descartadas", tick_dups: "Marcar las {n} que ya están en el archivo",
  filed_ok: "Archivado", looking: "Buscando el nombre...",
  from_saved: "Nombre de sus proveedores guardados", from_src: "Nombre obtenido de",
  tax_bad: "Este número no supera el dígito de control. Revíselo.",
  dup_title: "Puede que esta factura ya esté en el archivo",
  dup_body: "Ya hay un archivo con el mismo contenido, o con el mismo proveedor y número:",
  dup_force: "Archivar igualmente", cancel: "Cancelar",
  arch_all_comp: "Todas las empresas", arch_all_years: "Todos los años", arch_all_months: "Todos los meses", arch_all_kinds: "Gastos e ingresos",
  search: "Buscar nombre, número, NIF, categoría", no_docs: "No hay nada archivado para esta selección.",
  col_date: "Fecha", col_kind: "Tipo", col_party: "Proveedor / cliente", col_number: "Número", col_total: "Total", col_cat: "Categoría", col_paid: "Pagado",
  show_folder: "Mostrar en la carpeta", save_copy: "Guardar una copia", edit: "Editar datos", history: "Historial", remove: "Retirar",
  remove_q: "¿Retirar esta factura del archivo? El archivo va a _Removed y el registro queda en el historial. No se borra nada.",
  save: "Guardar", saved: "Guardado", copy_saved: "Copia guardada en", verify: "Comprobar el archivo",
  verify_ok: "Todos los archivos están intactos", verify_bad: "Archivos modificados después de archivarlos", verify_missing: "Archivos que faltan",
  h_filed: "Archivado", h_edited: "Datos modificados", h_removed: "Retirado", h_restored: "Restaurado",
  exp_title: "Paquete para el asesor", exp_period: "Periodo", p_month: "Mes", p_quarter: "Trimestre", p_year: "Año", p_custom: "Personalizado",
  year: "Año", month: "Mes", quarter: "Trimestre", from: "Desde", to: "Hasta", exp_kind: "Incluir",
  exp_lang: "Idioma del resumen", exp_found: "facturas en este periodo", exp_make: "Crear zip",
  exp_done: "Zip creado", exp_mail: "Escribir al asesor", exp_mail_note: "Su programa de correo se abre con el mensaje listo. Adjunte el zip usted mismo: los enlaces de correo no pueden añadir archivos.",
  exp_inside: "Contiene: los PDF en carpetas Año / Mes, y un resumen en Excel y CSV.",
  mail_subject: "Facturas", mail_body: "Hola:\n\nLe adjunto las facturas de {period} ({count} documentos), con un resumen en Excel.\n\nUn saludo,",
  set_companies: "Empresas", set_add_company: "Añadir empresa", set_company_name: "Nombre", set_company_short: "Nombre de la carpeta",
  set_company_tax: "NIF / UID", set_country: "País", set_currency: "Moneda principal",
  set_acc_name: "Asesor", set_acc_email: "Correo del asesor", delete: "Eliminar", docs: "documentos", doc1: "documento",
  set_folders: "Carpetas", set_library: "Carpeta del archivo", set_inbox: "Carpeta de entrada (vacío: dentro del archivo)", set_export: "Los zip van a (vacío: Descargas)",
  set_backup: "Carpeta de copia de seguridad (disco externo u otra nube)",
  set_names: "Nombres de archivo", set_pattern: "Modelo", set_pattern_help: "Campos: {date} {name} {number} {total} {currency} {kind} {category}",
  set_replace: "Sustituir / \\ : * ? \" < > | por", sp_space: "un espacio", sp_dash: "un guion", sp_under: "un guion bajo",
  set_split: "Separar gastos e ingresos en subcarpetas dentro de cada mes", example: "Ejemplo",
  set_online: "Búsqueda del nombre", set_online_on: "Buscar razones sociales en internet (VIES, registro UID suizo)",
  set_nifpt: "Clave API de NIF.PT (opcional, completa los NIF portugueses que VIES no nombra)",
  set_backup_t: "Copia de seguridad", backup_now: "Hacer copia ahora", backup_last: "Última copia", backup_never: "Nunca",
  backup_done: "Copia terminada", files_copied: "archivos copiados",
  backup_warn: "No hay copia de seguridad reciente. Sin una segunda copia, un ordenador perdido significa facturas perdidas.", backup_warn_btn: "Hacer copia ahora", backup_warn_hide: "Ocultar durante 7 días", backup_reminder: "Avisarme cuando no haya copia reciente (barra roja arriba)",
  set_check: "Comprobación del archivo", set_check_help: "Cada archivo recibe una huella (SHA-256) al archivarse. La comprobación compara cada archivo con su huella.",
  set_fonts: "Tipografías", set_fonts_help: "Prosto One y Catamaran vienen incluidas. Ponga una Calibri con licencia en la carpeta fonts para usarla en lugar de Carlito.",
  set_lang: "Idioma", set_about: "Carpeta de datos",
  setup_title: "Empiece por añadir la empresa o la persona a la que pertenecen las facturas.",
  setup_help: "Cree un perfil por empresa, por ejemplo usted como autónomo y su sociedad. Con el NIF, el programa asigna cada factura al perfil correcto por sí solo.",
  country_PT: "Portugal", country_CH: "Suiza", country_EU: "Otro país de la UE", country_OTHER: "Otro país",
  required: "obligatorio",
  err_company: "Elija la empresa.", err_kind: "Elija gasto o ingreso.", err_date: "Indique una fecha válida.",
  err_party: "Indique el nombre del proveedor o cliente.", err_total: "El total no es un número válido.",
  err_company_name: "Indique el nombre de la empresa.", err_company_has_docs: "Esta empresa tiene facturas archivadas y no se puede eliminar.",
  err_file_missing: "El archivo ya no está ahí.", err_file_locked: "El archivo está abierto en otro programa. Ciérrelo y vuelva a intentarlo.",
  err_copy_check: "La copia no coincide con el original. No se ha archivado nada. Vuelva a intentarlo.",
  err_not_found: "No encontrado.", err_folder: "Esa carpeta no se puede usar. Revise la ruta.",
  err_nothing_to_export: "No hay facturas en ese periodo.", err_period: "La fecha de inicio es posterior a la de fin.",
  err_no_backup_dir: "Elija primero una carpeta de copia de seguridad.", err_backup_inside: "La carpeta de copia no puede estar dentro de la carpeta del archivo.",
  err_backup_failed: "La copia se detuvo:", err_open: "No se ha podido abrir.",
  err_tax_format: "Esto no parece un NIF.", err_tax_check: "El número no supera el dígito de control.",
  err_lookup_off: "La búsqueda en internet está desactivada en Ajustes.", err_not_listed: "El número no figura en el registro.",
  err_no_name: "El registro no da nombre para este número. Escríbalo una vez; queda guardado.",
  err_offline: "Sin conexión a internet. Escriba el nombre; queda guardado.", err_service: "El registro no respondió. Escriba el nombre o inténtelo más tarde.",
  err_generic: "Algo ha fallado.",
  months: ["enero","febrero","marzo","abril","mayo","junio","julio","agosto","septiembre","octubre","noviembre","diciembre"]
}
};

// Property Investor: property documents, properties, checklists. Same keys in every language.
Object.assign(T.en, {
  err_prop_move_partial: "Saved, but {n} file(s) could not move to the new folder because they are open in another program. Close them and save the property again.",
  arch_all_types: "All types", backup_warn: "No recent backup. Without a second copy, a lost computer means lost documents.",
  fam_property_short: "Document", tab_props: "Properties", prop_new: "New property", prop_edit: "Edit property", prop_search: "Search reference, address, owner, article", close: "Close",
  prop_ref: "Reference", prop_address: "Address", prop_business: "Business", prop_status: "Status", prop_docs: "Documents",
  prop_ref_ph: "Your own reference, e.g. REF-0123", prop_typology: "Typology", prop_typology_ph: "T2, house, land, shop...", prop_place: "Parish / municipality",
  prop_artigo: "Matrix article (artigo matricial)", prop_descricao: "Land registry number (descrição)", prop_price: "Price (EUR)",
  prop_owner: "Owner", prop_owner_tax: "Owner tax number", prop_artigo_s: "Article", prop_descricao_s: "Registry",
  prop_form_help: "The article and the registry number let the program recognise this property's documents by itself. The reference and the address name the property's folder.",
  fam_property: "Property document", fam_property_pl: "Property documents", fam_invoice_pl: "Invoices", choose_property: "Choose the property...", choose_type: "Choose the document...",
  pg_property: "Property", pg_owner: "Owner", pg_mediation: "Mediation", pg_deal: "Deal", pg_other: "Other",
  pst_prospect: "Listing in progress", pst_active: "On the market", pst_reserved: "Reserved (CPCV)", pst_closed: "Sold / rented", pst_withdrawn: "Withdrawn",
  pst_open: "Open properties", pst_all: "All properties", biz_sale: "Sale", biz_rent: "Rent",
  cl_ok: "OK", cl_soon: "Expires in {n} days", cl_expired: "Expired {n} days ago", cl_missing: "Missing", cl_na: "Not applicable", cl_later: "Later",
  cl_expired_n: "expired", cl_soon_n: "expiring", cl_applies: "Needed again", cl_set_na: "Not applicable",
  need_property: "property missing", need_doc_type: "document type missing", need_expires: "valid-until date is before the issue date",
  warn_expired: "this document has already expired", col_party_prop: "Supplier, client or property", col_number_type: "Number or document",
  bulk_prop: "Property for the ticked files", bulk_done: "{n} file(s) set to {p}", inv_property: "Property (optional)", inv_no_property: "No property",
  property: "Property", prop_doc_type: "Document", issue_date: "Issue date", valid_until: "Valid until",
  exp_auto: "Proposed: valid {n} months from the issue date. Change it if the document says otherwise.", exp_none: "Leave empty when the document has no end date.",
  doc_number_opt: "Document number (optional)", issuer_opt: "Issued by (optional)", need_prop_dest: "Choose the property and the document",
  found_by_artigo: "Found by the matrix article", found_by_descricao: "Found by the land registry number", found_by_ref: "Found by the reference", found_by_address: "Found by the address: check it",
  prop_none: "No properties yet. Click + New property, or file a document and create the property from the inbox.", prop_none_filter: "No property matches.",
  prop_add_docs: "Add documents", prop_dossier: "Dossier zip", prop_checklist: "Documents", prop_other_docs: "Other documents", prop_older_docs: "Older versions",
  prop_invoices: "Invoices", prop_no_invoices: "No invoices linked to this property.", prop_delete: "Delete this property", prop_delete_q: "Delete this property? It has no documents.",
  prop_dossier_done: "Dossier ready", prop_dossier_help: "{n} document(s), in their folders, with the document checklist in Excel. Send it to the notary, the bank or the buyer's lawyer.",
  arch_all_fam: "Everything", arch_all_props: "All properties", exp_props_note: "Only invoices go to the accountant. Property documents go out with each property's dossier zip (Properties tab).",
  set_props: "Properties", set_alert_days: "Warn this many days before a document expires", set_prop_pattern: "Property document names",
  set_prop_pattern_help: "{type} document, {ref} reference, {date} issue date, {number} document number, {address} address, {issuer} issued by. New names apply to documents filed from now on.",
  set_checklists: "Documents each property needs", set_checklists_help: "The checklist of every property of that kind. One property can mark a document as not applicable. The months are the proposed validity.",
  months_short: "months", set_checklist_default: "Back to the default list",
  err_prop_ref: "Give the property a reference.", err_prop_ref_used: "Another property already has this reference.", err_prop_missing: "Choose the property.",
  err_prop_type: "Choose the kind of document.", err_expires: "The valid-until date is not a date.", err_expires_before: "The valid-until date is before the issue date.",
  err_prop_has_docs: "This property has documents and cannot be deleted. Mark it as withdrawn instead.",
  setup_intro: "A few choices before the first document. They decide how dates, folders and file names look. You can open this page again from Settings.",
  setup_locked_folders: "Fixed: documents are already filed with these folder names.", file_this: "File this document", fv_dup_q: "This document is already in the archive. File it again anyway?",
  undo_filing: "Filing of {n} document(s)", remove_q: "Remove this document from the archive? The file moves to _Removed and the record stays in the history. Nothing is deleted.",
  err_nothing_to_export: "There is nothing to export.", inbox_hint: "Every file is read on its own. Choose the property and the document where they are marked in red, then file them all at once."
});
Object.assign(T.pt, {
  err_prop_move_partial: "Guardado, mas {n} ficheiro(s) não passaram para a pasta nova porque estão abertos noutro programa. Feche-os e guarde o imóvel outra vez.",
  arch_all_types: "Todos os tipos", backup_warn: "Sem cópia de segurança recente. Sem uma segunda cópia, um computador perdido significa documentos perdidos.",
  fam_property_short: "Documento", tab_props: "Imóveis", prop_new: "Novo imóvel", prop_edit: "Editar imóvel", prop_search: "Procurar referência, morada, proprietário, artigo", close: "Fechar",
  prop_ref: "Referência", prop_address: "Morada", prop_business: "Negócio", prop_status: "Estado", prop_docs: "Documentos",
  prop_ref_ph: "A sua referência, por exemplo REF-0123", prop_typology: "Tipologia", prop_typology_ph: "T2, moradia, terreno, loja...", prop_place: "Freguesia / concelho",
  prop_artigo: "Artigo matricial", prop_descricao: "Descrição predial (n.º)", prop_price: "Preço (EUR)",
  prop_owner: "Proprietário", prop_owner_tax: "NIF do proprietário", prop_artigo_s: "Artigo", prop_descricao_s: "Descrição",
  prop_form_help: "Com o artigo matricial e a descrição predial o programa reconhece sozinho os documentos deste imóvel. A referência e a morada dão o nome à pasta do imóvel.",
  fam_property: "Documento do imóvel", fam_property_pl: "Documentos dos imóveis", fam_invoice_pl: "Faturas", choose_property: "Escolha o imóvel...", choose_type: "Escolha o documento...",
  pg_property: "Imóvel", pg_owner: "Proprietário", pg_mediation: "Mediação", pg_deal: "Negócio", pg_other: "Outros",
  pst_prospect: "Em angariação", pst_active: "Em comercialização", pst_reserved: "Reservado (CPCV)", pst_closed: "Vendido / arrendado", pst_withdrawn: "Retirado",
  pst_open: "Imóveis em curso", pst_all: "Todos os imóveis", biz_sale: "Venda", biz_rent: "Arrendamento",
  cl_ok: "OK", cl_soon: "Expira em {n} dias", cl_expired: "Expirou há {n} dias", cl_missing: "Em falta", cl_na: "Não se aplica", cl_later: "Mais tarde",
  cl_expired_n: "expirado(s)", cl_soon_n: "a expirar", cl_applies: "Volta a ser preciso", cl_set_na: "Não se aplica",
  need_property: "falta o imóvel", need_doc_type: "falta o tipo de documento", need_expires: "a data de validade é anterior à data de emissão",
  warn_expired: "este documento já expirou", col_party_prop: "Fornecedor, cliente ou imóvel", col_number_type: "Número ou documento",
  bulk_prop: "Imóvel para os ficheiros marcados", bulk_done: "{n} ficheiro(s) atribuído(s) a {p}", inv_property: "Imóvel (opcional)", inv_no_property: "Sem imóvel",
  property: "Imóvel", prop_doc_type: "Documento", issue_date: "Data de emissão", valid_until: "Válido até",
  exp_auto: "Proposta: válido {n} meses a partir da emissão. Altere se o documento disser outra coisa.", exp_none: "Deixe vazio quando o documento não tem validade.",
  doc_number_opt: "Número do documento (opcional)", issuer_opt: "Emitido por (opcional)", need_prop_dest: "Escolha o imóvel e o documento",
  found_by_artigo: "Encontrado pelo artigo matricial", found_by_descricao: "Encontrado pela descrição predial", found_by_ref: "Encontrado pela referência", found_by_address: "Encontrado pela morada: confirme",
  prop_none: "Ainda não há imóveis. Clique em + Novo imóvel, ou arquive um documento e crie o imóvel a partir da entrada.", prop_none_filter: "Nenhum imóvel corresponde.",
  prop_add_docs: "Adicionar documentos", prop_dossier: "Dossiê em zip", prop_checklist: "Documentos", prop_other_docs: "Outros documentos", prop_older_docs: "Versões anteriores",
  prop_invoices: "Faturas", prop_no_invoices: "Nenhuma fatura ligada a este imóvel.", prop_delete: "Apagar este imóvel", prop_delete_q: "Apagar este imóvel? Não tem documentos.",
  prop_dossier_done: "Dossiê pronto", prop_dossier_help: "{n} documento(s), nas suas pastas, com a lista de documentos em Excel. Envie ao notário, ao banco ou ao advogado do comprador.",
  arch_all_fam: "Tudo", arch_all_props: "Todos os imóveis", exp_props_note: "Só as faturas vão para o contabilista. Os documentos dos imóveis saem no dossiê em zip de cada imóvel (separador Imóveis).",
  set_props: "Imóveis", set_alert_days: "Avisar quantos dias antes de um documento expirar", set_prop_pattern: "Nomes dos documentos dos imóveis",
  set_prop_pattern_help: "{type} documento, {ref} referência, {date} data de emissão, {number} número do documento, {address} morada, {issuer} emitido por. Os nomes novos aplicam-se aos documentos arquivados a partir de agora.",
  set_checklists: "Documentos que cada imóvel precisa", set_checklists_help: "A lista de documentos de cada imóvel desse tipo. Em cada imóvel pode marcar um documento como não aplicável. Os meses são a validade proposta.",
  months_short: "meses", set_checklist_default: "Voltar à lista inicial",
  err_prop_ref: "Dê uma referência ao imóvel.", err_prop_ref_used: "Já existe outro imóvel com esta referência.", err_prop_missing: "Escolha o imóvel.",
  err_prop_type: "Escolha o tipo de documento.", err_expires: "A data de validade não é uma data.", err_expires_before: "A data de validade é anterior à data de emissão.",
  err_prop_has_docs: "Este imóvel tem documentos e não pode ser apagado. Marque-o como retirado.",
  setup_intro: "Algumas escolhas antes do primeiro documento. Definem o aspeto das datas, das pastas e dos nomes dos ficheiros. Pode voltar a esta página nas Definições.",
  setup_locked_folders: "Fixo: já há documentos arquivados com estes nomes de pastas.", file_this: "Arquivar este documento", fv_dup_q: "Este documento já está no arquivo. Arquivar outra vez?",
  undo_filing: "Arquivo de {n} documento(s)", remove_q: "Retirar este documento do arquivo? O ficheiro passa para _Removed e o registo fica no histórico. Nada é apagado.",
  err_nothing_to_export: "Não há nada para exportar.", inbox_hint: "Cada ficheiro é lido sozinho. Escolha o imóvel e o documento onde estiver a vermelho e arquive tudo de uma vez."
});
Object.assign(T.fr, {
  err_prop_move_partial: "Enregistré, mais {n} fichier(s) n'ont pas pu aller dans le nouveau dossier car ils sont ouverts dans un autre programme. Fermez-les et enregistrez le bien à nouveau.",
  arch_all_types: "Tous les types", backup_warn: "Pas de sauvegarde récente. Sans deuxième copie, un ordinateur perdu signifie des documents perdus.",
  fam_property_short: "Document", tab_props: "Biens", prop_new: "Nouveau bien", prop_edit: "Modifier le bien", prop_search: "Chercher référence, adresse, propriétaire, article", close: "Fermer",
  prop_ref: "Référence", prop_address: "Adresse", prop_business: "Opération", prop_status: "Statut", prop_docs: "Documents",
  prop_ref_ph: "Votre référence, par exemple REF-0123", prop_typology: "Typologie", prop_typology_ph: "T2, maison, terrain, commerce...", prop_place: "Paroisse / commune",
  prop_artigo: "Article matriciel", prop_descricao: "Numéro au registre foncier", prop_price: "Prix (EUR)",
  prop_owner: "Propriétaire", prop_owner_tax: "N° fiscal du propriétaire", prop_artigo_s: "Article", prop_descricao_s: "Registre",
  prop_form_help: "Avec l'article et le numéro du registre, le programme reconnaît seul les documents de ce bien. La référence et l'adresse donnent son nom au dossier du bien.",
  fam_property: "Document du bien", fam_property_pl: "Documents des biens", fam_invoice_pl: "Factures", choose_property: "Choisir le bien...", choose_type: "Choisir le document...",
  pg_property: "Bien", pg_owner: "Propriétaire", pg_mediation: "Mandat", pg_deal: "Transaction", pg_other: "Autres",
  pst_prospect: "Rentrée en cours", pst_active: "En vente", pst_reserved: "Réservé (CPCV)", pst_closed: "Vendu / loué", pst_withdrawn: "Retiré",
  pst_open: "Biens en cours", pst_all: "Tous les biens", biz_sale: "Vente", biz_rent: "Location",
  cl_ok: "OK", cl_soon: "Expire dans {n} jours", cl_expired: "Expiré depuis {n} jours", cl_missing: "Manquant", cl_na: "Sans objet", cl_later: "Plus tard",
  cl_expired_n: "expiré(s)", cl_soon_n: "bientôt expiré(s)", cl_applies: "De nouveau requis", cl_set_na: "Sans objet",
  need_property: "bien manquant", need_doc_type: "type de document manquant", need_expires: "la date de validité précède la date d'émission",
  warn_expired: "ce document a déjà expiré", col_party_prop: "Fournisseur, client ou bien", col_number_type: "Numéro ou document",
  bulk_prop: "Bien pour les fichiers cochés", bulk_done: "{n} fichier(s) attribué(s) à {p}", inv_property: "Bien (facultatif)", inv_no_property: "Aucun bien",
  property: "Bien", prop_doc_type: "Document", issue_date: "Date d'émission", valid_until: "Valable jusqu'au",
  exp_auto: "Proposé : valable {n} mois après l'émission. Changez-le si le document dit autre chose.", exp_none: "Laissez vide si le document n'a pas de fin de validité.",
  doc_number_opt: "Numéro du document (facultatif)", issuer_opt: "Émis par (facultatif)", need_prop_dest: "Choisissez le bien et le document",
  found_by_artigo: "Trouvé par l'article matriciel", found_by_descricao: "Trouvé par le numéro du registre", found_by_ref: "Trouvé par la référence", found_by_address: "Trouvé par l'adresse : à vérifier",
  prop_none: "Aucun bien pour l'instant. Cliquez sur + Nouveau bien, ou classez un document et créez le bien depuis la boîte de réception.", prop_none_filter: "Aucun bien ne correspond.",
  prop_add_docs: "Ajouter des documents", prop_dossier: "Dossier en zip", prop_checklist: "Documents", prop_other_docs: "Autres documents", prop_older_docs: "Anciennes versions",
  prop_invoices: "Factures", prop_no_invoices: "Aucune facture liée à ce bien.", prop_delete: "Supprimer ce bien", prop_delete_q: "Supprimer ce bien ? Il n'a aucun document.",
  prop_dossier_done: "Dossier prêt", prop_dossier_help: "{n} document(s), dans leurs dossiers, avec la liste des documents en Excel. À envoyer au notaire, à la banque ou à l'avocat de l'acheteur.",
  arch_all_fam: "Tout", arch_all_props: "Tous les biens", exp_props_note: "Seules les factures vont au comptable. Les documents des biens partent avec le dossier zip de chaque bien (onglet Biens).",
  set_props: "Biens", set_alert_days: "Prévenir ce nombre de jours avant l'expiration d'un document", set_prop_pattern: "Noms des documents des biens",
  set_prop_pattern_help: "{type} document, {ref} référence, {date} date d'émission, {number} numéro du document, {address} adresse, {issuer} émis par. Les nouveaux noms s'appliquent aux documents classés à partir de maintenant.",
  set_checklists: "Documents requis pour chaque bien", set_checklists_help: "La liste de chaque bien de ce type. Chaque bien peut marquer un document comme sans objet. Les mois sont la validité proposée.",
  months_short: "mois", set_checklist_default: "Revenir à la liste de départ",
  err_prop_ref: "Donnez une référence au bien.", err_prop_ref_used: "Un autre bien a déjà cette référence.", err_prop_missing: "Choisissez le bien.",
  err_prop_type: "Choisissez le type de document.", err_expires: "La date de validité n'est pas une date.", err_expires_before: "La date de validité précède la date d'émission.",
  err_prop_has_docs: "Ce bien a des documents et ne peut pas être supprimé. Marquez-le comme retiré.",
  setup_intro: "Quelques choix avant le premier document. Ils décident de l'aspect des dates, des dossiers et des noms de fichiers. Cette page s'ouvre à nouveau depuis les Réglages.",
  setup_locked_folders: "Fixé : des documents sont déjà classés avec ces noms de dossiers.", file_this: "Classer ce document", fv_dup_q: "Ce document est déjà dans l'archive. Le classer quand même ?",
  undo_filing: "Classement de {n} document(s)", remove_q: "Retirer ce document de l'archive ? Le fichier va dans _Removed et la fiche reste dans l'historique. Rien n'est supprimé.",
  err_nothing_to_export: "Il n'y a rien à exporter.", inbox_hint: "Chaque fichier est lu séparément. Choisissez le bien et le document là où c'est marqué en rouge, puis classez tout d'un coup."
});
Object.assign(T.es, {
  err_prop_move_partial: "Guardado, pero {n} archivo(s) no pasaron a la carpeta nueva porque están abiertos en otro programa. Ciérrelos y guarde el inmueble otra vez.",
  arch_all_types: "Todos los tipos", backup_warn: "Sin copia de seguridad reciente. Sin una segunda copia, un ordenador perdido significa documentos perdidos.",
  fam_property_short: "Documento", tab_props: "Inmuebles", prop_new: "Nuevo inmueble", prop_edit: "Editar inmueble", prop_search: "Buscar referencia, dirección, propietario, artículo", close: "Cerrar",
  prop_ref: "Referencia", prop_address: "Dirección", prop_business: "Operación", prop_status: "Estado", prop_docs: "Documentos",
  prop_ref_ph: "Su referencia, por ejemplo REF-0123", prop_typology: "Tipología", prop_typology_ph: "T2, casa, terreno, local...", prop_place: "Parroquia / municipio",
  prop_artigo: "Artículo matricial", prop_descricao: "Número registral (descrição)", prop_price: "Precio (EUR)",
  prop_owner: "Propietario", prop_owner_tax: "NIF del propietario", prop_artigo_s: "Artículo", prop_descricao_s: "Registro",
  prop_form_help: "Con el artículo y el número registral el programa reconoce solo los documentos de este inmueble. La referencia y la dirección dan nombre a su carpeta.",
  fam_property: "Documento del inmueble", fam_property_pl: "Documentos de inmuebles", fam_invoice_pl: "Facturas", choose_property: "Elija el inmueble...", choose_type: "Elija el documento...",
  pg_property: "Inmueble", pg_owner: "Propietario", pg_mediation: "Mediación", pg_deal: "Operación", pg_other: "Otros",
  pst_prospect: "En captación", pst_active: "En venta", pst_reserved: "Reservado (CPCV)", pst_closed: "Vendido / alquilado", pst_withdrawn: "Retirado",
  pst_open: "Inmuebles en curso", pst_all: "Todos los inmuebles", biz_sale: "Venta", biz_rent: "Alquiler",
  cl_ok: "OK", cl_soon: "Caduca en {n} días", cl_expired: "Caducó hace {n} días", cl_missing: "Falta", cl_na: "No aplica", cl_later: "Más adelante",
  cl_expired_n: "caducado(s)", cl_soon_n: "por caducar", cl_applies: "Vuelve a ser necesario", cl_set_na: "No aplica",
  need_property: "falta el inmueble", need_doc_type: "falta el tipo de documento", need_expires: "la fecha de validez es anterior a la de emisión",
  warn_expired: "este documento ya ha caducado", col_party_prop: "Proveedor, cliente o inmueble", col_number_type: "Número o documento",
  bulk_prop: "Inmueble para los archivos marcados", bulk_done: "{n} archivo(s) asignado(s) a {p}", inv_property: "Inmueble (opcional)", inv_no_property: "Sin inmueble",
  property: "Inmueble", prop_doc_type: "Documento", issue_date: "Fecha de emisión", valid_until: "Válido hasta",
  exp_auto: "Propuesto: válido {n} meses desde la emisión. Cámbielo si el documento dice otra cosa.", exp_none: "Déjelo vacío si el documento no caduca.",
  doc_number_opt: "Número del documento (opcional)", issuer_opt: "Emitido por (opcional)", need_prop_dest: "Elija el inmueble y el documento",
  found_by_artigo: "Encontrado por el artículo matricial", found_by_descricao: "Encontrado por el número registral", found_by_ref: "Encontrado por la referencia", found_by_address: "Encontrado por la dirección: revíselo",
  prop_none: "Todavía no hay inmuebles. Pulse + Nuevo inmueble, o archive un documento y cree el inmueble desde la bandeja.", prop_none_filter: "Ningún inmueble coincide.",
  prop_add_docs: "Añadir documentos", prop_dossier: "Dosier en zip", prop_checklist: "Documentos", prop_other_docs: "Otros documentos", prop_older_docs: "Versiones anteriores",
  prop_invoices: "Facturas", prop_no_invoices: "Ninguna factura vinculada a este inmueble.", prop_delete: "Borrar este inmueble", prop_delete_q: "¿Borrar este inmueble? No tiene documentos.",
  prop_dossier_done: "Dosier listo", prop_dossier_help: "{n} documento(s), en sus carpetas, con la lista de documentos en Excel. Envíelo al notario, al banco o al abogado del comprador.",
  arch_all_fam: "Todo", arch_all_props: "Todos los inmuebles", exp_props_note: "Solo las facturas van al gestor. Los documentos de los inmuebles salen en el dosier zip de cada inmueble (pestaña Inmuebles).",
  set_props: "Inmuebles", set_alert_days: "Avisar estos días antes de que caduque un documento", set_prop_pattern: "Nombres de los documentos de inmuebles",
  set_prop_pattern_help: "{type} documento, {ref} referencia, {date} fecha de emisión, {number} número del documento, {address} dirección, {issuer} emitido por. Los nombres nuevos se aplican a lo que se archive a partir de ahora.",
  set_checklists: "Documentos que necesita cada inmueble", set_checklists_help: "La lista de cada inmueble de ese tipo. Cada inmueble puede marcar un documento como no aplicable. Los meses son la validez propuesta.",
  months_short: "meses", set_checklist_default: "Volver a la lista inicial",
  err_prop_ref: "Dé una referencia al inmueble.", err_prop_ref_used: "Otro inmueble ya tiene esta referencia.", err_prop_missing: "Elija el inmueble.",
  err_prop_type: "Elija el tipo de documento.", err_expires: "La fecha de validez no es una fecha.", err_expires_before: "La fecha de validez es anterior a la de emisión.",
  err_prop_has_docs: "Este inmueble tiene documentos y no se puede borrar. Márquelo como retirado.",
  setup_intro: "Unas elecciones antes del primer documento. Deciden cómo se ven las fechas, las carpetas y los nombres de archivo. Puede volver a esta página desde Ajustes.",
  setup_locked_folders: "Fijo: ya hay documentos archivados con estos nombres de carpeta.", file_this: "Archivar este documento", fv_dup_q: "Este documento ya está en el archivo. ¿Archivarlo de nuevo?",
  undo_filing: "Archivo de {n} documento(s)", remove_q: "¿Quitar este documento del archivo? El archivo pasa a _Removed y el registro queda en el historial. No se borra nada.",
  err_nothing_to_export: "No hay nada que exportar.", inbox_hint: "Cada archivo se lee por separado. Elija el inmueble y el documento donde esté en rojo y archívelo todo de una vez."
});

// V2: processes, stages, tasks, people. Same keys in every language.
Object.assign(T.pt, {
  people_search: "Procurar nome, NIF, telefone",
  bulk_prop: "Processo para os ficheiros marcados", inbox_hint: "Cada ficheiro é lido sozinho. Escolha o processo e o documento onde estiver a vermelho e arquive tudo de uma vez.", col_party_prop: "Fornecedor, cliente ou processo", inv_property: "Processo (opcional)", inv_no_property: "Sem processo", need_property: "falta o processo", need_prop_dest: "Escolha o processo e o documento",
  prop_no_invoices: "Nenhuma fatura ligada a este processo.",
  tab_board: "Quadro", tab_people: "Pessoas", tab_docs: "Documentos", tab_closed: "Arquivo", board_search: "Procurar referência, morada, proprietário",
  proc_new: "Novo processo", proc_old: "Organizar processo antigo", proc_edit: "Editar processo", board_empty: "Ainda não há processos em curso. Comece com + Novo processo, ou organize um processo antigo.",
  person_new: "Nova pessoa", person_edit: "Editar pessoa", person_name: "Nome", person_tax: "NIF", person_phone: "Telefone", person_email: "Email", processes: "Processos",
  year: "Ano", closed_on: "Fechado em", proc_closed_short: "arquivado", process: "Processo", choose_property: "Escolha o processo...",
  qt_help: "Tecla 1 a 9 escolhe o documento, Enter arquiva e passa ao seguinte.", inbox_only: "Só os ficheiros de", inbox_show_all: "Ver toda a entrada",
  back_to_proc: "Voltar ao processo", inbox_empty_proc: "Não há ficheiros por arquivar neste processo.",
  ask_proc_title: "{n} ficheiro(s) recebido(s). Para que processo são?", ask_proc_help: "Escolha o processo e todos os ficheiros ficam com ele. Depois só falta o tipo de cada documento.",
  ask_proc_found: "{n} reconhecido(s)", ask_proc_mixed: "Vários processos: decidir um a um",
  task_overdue_n: "tarefa(s) atrasada(s)", deed_in: "Escritura em {n} dias", deed: "Escritura", late_days: "atrasado {n} dias", today: "hoje", in_days: "em {n} dias",
  docs_short: "documentos", tasks_short: "tarefas", commission: "Comissão", commission_ph: "5% ou valor",
  proc_done: "Concluído", proc_withdrawn: "Retirado", stage_next: "Avançar", proc_close: "Fechar e arquivar", proc_reopen: "Reabrir",
  stage_set_here: "Pôr o processo nesta etapa", stage_current: "Etapa atual", stage_no_docs: "Esta etapa não pede documentos.", tasks: "Tarefas", due: "Prazo",
  no_tasks: "Sem tarefas nesta etapa.", task_add_ph: "Nova tarefa e Enter", photos: "Fotografias",
  proc_drop: "Largue aqui os documentos deste processo", proc_drop_help: "Ficam logo ligados a este processo. Só falta escolher o tipo de cada um.",
  proc_sort_n: "Arquivar {n} ficheiro(s)", people: "Pessoas",
  role_owner: "Proprietário", role_buyer: "Comprador", role_tenant: "Arrendatário", role_notary: "Notário", role_bank: "Banco", role_lawyer: "Advogado", role_other: "Outro",
  no_people: "Ainda sem pessoas ligadas.", no_people_all: "Ainda não há pessoas.", person_add: "Ligar pessoa", person_role: "Papel no processo", person_existing: "Pessoa já registada",
  key_dates: "Datas", cpcv_date: "Data do CPCV", deed_date: "Data da escritura", mediation_until: "Contrato de mediação válido até",
  notes: "Notas", note_ph: "O que aconteceu, o que foi combinado...", note_add: "Juntar nota",
  proc_withdraw: "Retirar o processo", stage_moved: "Processo em {s}", proc_withdraw_q: "Retirar este processo? A pasta vai para o Arquivo e deixa de dar avisos. Pode ser reaberto.",
  proc_close_q: "Fechar e arquivar este processo? A pasta vai para o Arquivo com o dossiê final em zip. Pode ser reaberto.",
  proc_close_open: "Atenção: faltam {d} documento(s) e há {t} tarefa(s) por fazer.", proc_archived: "Processo arquivado",
  proc_reopen_q: "Reabrir este processo? A pasta volta para Processos.", task_del_q: "Apagar esta tarefa?",
  proc_old_help: "Para um processo que já avançou ou terminou: escolha a etapa a que chegou. As tarefas das etapas anteriores ficam feitas.",
  stage_reached: "Etapa a que chegou", stage_start: "Etapa inicial", closed_none: "Ainda não há processos arquivados.", user_now: "A trabalhar: {u}",
  set_users: "Quem trabalha no programa", set_users_ph: "Por exemplo: Rui, Marta", set_users_help: "Com nomes aqui aparece no topo a escolha de quem está a trabalhar, e cada tarefa, nota e documento fica com o nome.",
  set_stages: "Etapas", set_stages_help: "Os documentos que cada etapa pede e as tarefas com que começa. As tarefas mudadas valem para os processos novos.",
  set_stage_docs: "Documentos pedidos", set_stage_tasks: "Tarefas (uma por linha)", set_stages_default: "Voltar às etapas iniciais", set_stages_default_q: "Voltar aos documentos e tarefas iniciais de todas as etapas?",
  h_property_created: "Processo criado", h_property_edited: "Dados alterados", h_stage: "Etapa", h_archived: "Arquivado", h_reopened: "Reaberto", h_task_done: "Tarefa feita",
  h_task_undone: "Tarefa reaberta", h_task_added: "Tarefa nova", h_task_deleted: "Tarefa apagada", h_person_linked: "Pessoa ligada", h_person_unlinked: "Pessoa desligada",
  h_dossier_exported: "Dossiê exportado",
  err_stage: "Esta etapa não existe neste tipo de negócio.", err_archived: "O processo está arquivado. Reabra-o primeiro.", err_folder_exists: "Já existe uma pasta com este nome no destino.",
  err_task_title: "Escreva a tarefa.", err_note_empty: "Escreva a nota.", err_person_name: "Escreva o nome.", err_person_tax_used: "Já existe uma pessoa com este NIF.",
  err_person_linked: "Esta pessoa está ligada a processos e não pode ser apagada.",
  prop_delete: "Apagar este processo", prop_delete_q: "Apagar este processo? Não tem documentos.", arch_all_props: "Todos os processos",
  err_prop_has_docs: "Este processo tem documentos e não pode ser apagado. Retire-o em vez disso.",
  prop_form_help: "Com o artigo matricial e a descrição predial o programa reconhece sozinho os documentos deste imóvel. A referência e a morada dão o nome à pasta do processo.",
  exp_props_note: "Só as faturas vão para o contabilista. Os documentos dos processos saem no dossiê em zip de cada processo."
});
Object.assign(T.en, {
  people_search: "Search name, tax number, phone",
  bulk_prop: "Process for the ticked files", inbox_hint: "Every file is read on its own. Choose the process and the document where they are marked in red, then file them all at once.", col_party_prop: "Supplier, client or process", inv_property: "Process (optional)", inv_no_property: "No process", need_property: "process missing", need_prop_dest: "Choose the process and the document",
  prop_no_invoices: "No invoices linked to this process.",
  tab_board: "Board", tab_people: "People", tab_docs: "Documents", tab_closed: "Archive", board_search: "Search reference, address, owner",
  proc_new: "New process", proc_old: "Organize an old process", proc_edit: "Edit process", board_empty: "No open processes yet. Start with + New process, or organize an old one.",
  person_new: "New person", person_edit: "Edit person", person_name: "Name", person_tax: "Tax number", person_phone: "Phone", person_email: "Email", processes: "Processes",
  year: "Year", closed_on: "Closed on", proc_closed_short: "archived", process: "Process", choose_property: "Choose the process...",
  qt_help: "Keys 1 to 9 pick the document, Enter files it and opens the next one.", inbox_only: "Only the files of", inbox_show_all: "Show the whole inbox",
  back_to_proc: "Back to the process", inbox_empty_proc: "No files waiting for this process.",
  ask_proc_title: "{n} file(s) received. Which process are they for?", ask_proc_help: "Pick the process and every file goes with it. Then only the kind of each document is left.",
  ask_proc_found: "{n} recognised", ask_proc_mixed: "Several processes: decide one by one",
  task_overdue_n: "overdue task(s)", deed_in: "Deed in {n} days", deed: "Deed", late_days: "{n} days late", today: "today", in_days: "in {n} days",
  docs_short: "documents", tasks_short: "tasks", commission: "Commission", commission_ph: "5% or amount",
  proc_done: "Done", proc_withdrawn: "Withdrawn", stage_next: "Next", proc_close: "Close and archive", proc_reopen: "Reopen",
  stage_set_here: "Move the process to this stage", stage_current: "Current stage", stage_no_docs: "This stage asks for no documents.", tasks: "Tasks", due: "Due",
  no_tasks: "No tasks in this stage.", task_add_ph: "New task and Enter", photos: "Photos",
  proc_drop: "Drop this process's documents here", proc_drop_help: "They are linked to this process straight away. Only the kind of each one is left.",
  proc_sort_n: "File {n} file(s)", people: "People",
  role_owner: "Owner", role_buyer: "Buyer", role_tenant: "Tenant", role_notary: "Notary", role_bank: "Bank", role_lawyer: "Lawyer", role_other: "Other",
  no_people: "No people linked yet.", no_people_all: "No people yet.", person_add: "Link a person", person_role: "Role in the process", person_existing: "Person already saved",
  key_dates: "Dates", cpcv_date: "CPCV date", deed_date: "Deed date", mediation_until: "Mediation contract valid until",
  notes: "Notes", note_ph: "What happened, what was agreed...", note_add: "Add note",
  proc_withdraw: "Withdraw the process", stage_moved: "Process now in {s}", proc_withdraw_q: "Withdraw this process? Its folder goes to the Archive and stops giving warnings. It can be reopened.",
  proc_close_q: "Close and archive this process? Its folder goes to the Archive with the final dossier zip. It can be reopened.",
  proc_close_open: "Note: {d} document(s) are missing and {t} task(s) are not done.", proc_archived: "Process archived",
  proc_reopen_q: "Reopen this process? Its folder goes back to Processes.", task_del_q: "Delete this task?",
  proc_old_help: "For a process that already moved on or ended: choose the stage it reached. The tasks of the earlier stages are marked done.",
  stage_reached: "Stage reached", stage_start: "First stage", closed_none: "No archived processes yet.", user_now: "Working: {u}",
  set_users: "Who works in the program", set_users_ph: "For example: Rui, Marta", set_users_help: "With names here, the top bar asks who is working, and every task, note and document records the name.",
  set_stages: "Stages", set_stages_help: "The documents each stage asks for and the tasks it starts with. Changed tasks apply to new processes.",
  set_stage_docs: "Documents asked for", set_stage_tasks: "Tasks (one per line)", set_stages_default: "Back to the default stages", set_stages_default_q: "Go back to the default documents and tasks of every stage?",
  h_property_created: "Process created", h_property_edited: "Details changed", h_stage: "Stage", h_archived: "Archived", h_reopened: "Reopened", h_task_done: "Task done",
  h_task_undone: "Task reopened", h_task_added: "New task", h_task_deleted: "Task deleted", h_person_linked: "Person linked", h_person_unlinked: "Person unlinked",
  h_dossier_exported: "Dossier exported",
  err_stage: "This stage does not exist for this kind of business.", err_archived: "The process is archived. Reopen it first.", err_folder_exists: "A folder with this name already exists there.",
  err_task_title: "Write the task.", err_note_empty: "Write the note.", err_person_name: "Write the name.", err_person_tax_used: "A person with this tax number already exists.",
  err_person_linked: "This person is linked to processes and cannot be deleted.",
  prop_delete: "Delete this process", prop_delete_q: "Delete this process? It has no documents.", arch_all_props: "All processes",
  err_prop_has_docs: "This process has documents and cannot be deleted. Withdraw it instead.",
  prop_form_help: "With the matrix article and the land registry number the program recognises this property's documents by itself. The reference and the address name the process folder.",
  exp_props_note: "Only invoices go to the accountant. Process documents go out with each process's dossier zip."
});
Object.assign(T.fr, {
  people_search: "Chercher nom, n° fiscal, téléphone",
  bulk_prop: "Dossier pour les fichiers cochés", inbox_hint: "Chaque fichier est lu séparément. Choisissez le dossier et le document là où c'est en rouge, puis classez tout d'un coup.", col_party_prop: "Fournisseur, client ou dossier", inv_property: "Dossier (facultatif)", inv_no_property: "Aucun dossier", need_property: "dossier manquant", need_prop_dest: "Choisissez le dossier et le document",
  prop_no_invoices: "Aucune facture liée à ce dossier.",
  tab_board: "Tableau", tab_people: "Personnes", tab_docs: "Documents", tab_closed: "Archives", board_search: "Chercher référence, adresse, propriétaire",
  proc_new: "Nouveau dossier", proc_old: "Organiser un ancien dossier", proc_edit: "Modifier le dossier", board_empty: "Aucun dossier en cours. Commencez par + Nouveau dossier, ou organisez un ancien dossier.",
  person_new: "Nouvelle personne", person_edit: "Modifier la personne", person_name: "Nom", person_tax: "N° fiscal", person_phone: "Téléphone", person_email: "Email", processes: "Dossiers",
  year: "Année", closed_on: "Clôturé le", proc_closed_short: "archivé", process: "Dossier", choose_property: "Choisir le dossier...",
  qt_help: "Les touches 1 à 9 choisissent le document, Entrée le classe et ouvre le suivant.", inbox_only: "Seulement les fichiers de", inbox_show_all: "Voir toute la boîte",
  back_to_proc: "Retour au dossier", inbox_empty_proc: "Aucun fichier en attente pour ce dossier.",
  ask_proc_title: "{n} fichier(s) reçu(s). Pour quel dossier ?", ask_proc_help: "Choisissez le dossier et tous les fichiers y vont. Il ne reste que le type de chaque document.",
  ask_proc_found: "{n} reconnu(s)", ask_proc_mixed: "Plusieurs dossiers : décider un par un",
  task_overdue_n: "tâche(s) en retard", deed_in: "Acte dans {n} jours", deed: "Acte", late_days: "{n} jours de retard", today: "aujourd'hui", in_days: "dans {n} jours",
  docs_short: "documents", tasks_short: "tâches", commission: "Commission", commission_ph: "5 % ou montant",
  proc_done: "Terminé", proc_withdrawn: "Retiré", stage_next: "Étape suivante", proc_close: "Clôturer et archiver", proc_reopen: "Rouvrir",
  stage_set_here: "Mettre le dossier à cette étape", stage_current: "Étape actuelle", stage_no_docs: "Cette étape ne demande aucun document.", tasks: "Tâches", due: "Échéance",
  no_tasks: "Aucune tâche à cette étape.", task_add_ph: "Nouvelle tâche puis Entrée", photos: "Photos",
  proc_drop: "Déposez ici les documents de ce dossier", proc_drop_help: "Ils sont liés tout de suite à ce dossier. Il ne reste que le type de chacun.",
  proc_sort_n: "Classer {n} fichier(s)", people: "Personnes",
  role_owner: "Propriétaire", role_buyer: "Acheteur", role_tenant: "Locataire", role_notary: "Notaire", role_bank: "Banque", role_lawyer: "Avocat", role_other: "Autre",
  no_people: "Aucune personne liée.", no_people_all: "Aucune personne pour l'instant.", person_add: "Lier une personne", person_role: "Rôle dans le dossier", person_existing: "Personne déjà enregistrée",
  key_dates: "Dates", cpcv_date: "Date du CPCV", deed_date: "Date de l'acte", mediation_until: "Mandat valable jusqu'au",
  notes: "Notes", note_ph: "Ce qui s'est passé, ce qui a été convenu...", note_add: "Ajouter la note",
  proc_withdraw: "Retirer le dossier", stage_moved: "Dossier à l'étape {s}", proc_withdraw_q: "Retirer ce dossier ? Son dossier part aux Archives et ne donne plus d'alertes. Il peut être rouvert.",
  proc_close_q: "Clôturer et archiver ce dossier ? Il part aux Archives avec le dossier final en zip. Il peut être rouvert.",
  proc_close_open: "Attention : {d} document(s) manquent et {t} tâche(s) ne sont pas faites.", proc_archived: "Dossier archivé",
  proc_reopen_q: "Rouvrir ce dossier ? Il revient dans Dossiers.", task_del_q: "Supprimer cette tâche ?",
  proc_old_help: "Pour un dossier déjà avancé ou terminé : choisissez l'étape atteinte. Les tâches des étapes précédentes sont marquées faites.",
  stage_reached: "Étape atteinte", stage_start: "Première étape", closed_none: "Aucun dossier archivé pour l'instant.", user_now: "Au travail : {u}",
  set_users: "Qui travaille dans le programme", set_users_ph: "Par exemple : Rui, Marta", set_users_help: "Avec des noms ici, la barre du haut demande qui travaille, et chaque tâche, note et document garde le nom.",
  set_stages: "Étapes", set_stages_help: "Les documents demandés à chaque étape et les tâches de départ. Les tâches modifiées valent pour les nouveaux dossiers.",
  set_stage_docs: "Documents demandés", set_stage_tasks: "Tâches (une par ligne)", set_stages_default: "Revenir aux étapes de départ", set_stages_default_q: "Revenir aux documents et tâches de départ de toutes les étapes ?",
  h_property_created: "Dossier créé", h_property_edited: "Données modifiées", h_stage: "Étape", h_archived: "Archivé", h_reopened: "Rouvert", h_task_done: "Tâche faite",
  h_task_undone: "Tâche rouverte", h_task_added: "Nouvelle tâche", h_task_deleted: "Tâche supprimée", h_person_linked: "Personne liée", h_person_unlinked: "Personne retirée",
  h_dossier_exported: "Dossier exporté",
  err_stage: "Cette étape n'existe pas pour ce type d'opération.", err_archived: "Le dossier est archivé. Rouvrez-le d'abord.", err_folder_exists: "Un dossier de ce nom existe déjà à cet endroit.",
  err_task_title: "Écrivez la tâche.", err_note_empty: "Écrivez la note.", err_person_name: "Écrivez le nom.", err_person_tax_used: "Une personne avec ce numéro fiscal existe déjà.",
  err_person_linked: "Cette personne est liée à des dossiers et ne peut pas être supprimée.",
  prop_delete: "Supprimer ce dossier", prop_delete_q: "Supprimer ce dossier ? Il n'a aucun document.", arch_all_props: "Tous les dossiers",
  err_prop_has_docs: "Ce dossier a des documents et ne peut pas être supprimé. Retirez-le plutôt.",
  prop_form_help: "Avec l'article et le numéro du registre, le programme reconnaît seul les documents de ce bien. La référence et l'adresse donnent son nom au dossier.",
  exp_props_note: "Seules les factures vont au comptable. Les documents des dossiers partent avec le dossier zip de chacun."
});
Object.assign(T.es, {
  people_search: "Buscar nombre, NIF, teléfono",
  bulk_prop: "Proceso para los archivos marcados", inbox_hint: "Cada archivo se lee por separado. Elija el proceso y el documento donde esté en rojo y archívelo todo de una vez.", col_party_prop: "Proveedor, cliente o proceso", inv_property: "Proceso (opcional)", inv_no_property: "Sin proceso", need_property: "falta el proceso", need_prop_dest: "Elija el proceso y el documento",
  prop_no_invoices: "Ninguna factura vinculada a este proceso.",
  tab_board: "Tablero", tab_people: "Personas", tab_docs: "Documentos", tab_closed: "Archivo", board_search: "Buscar referencia, dirección, propietario",
  proc_new: "Nuevo proceso", proc_old: "Organizar un proceso antiguo", proc_edit: "Editar proceso", board_empty: "Aún no hay procesos en curso. Empiece con + Nuevo proceso, u organice uno antiguo.",
  person_new: "Nueva persona", person_edit: "Editar persona", person_name: "Nombre", person_tax: "NIF", person_phone: "Teléfono", person_email: "Email", processes: "Procesos",
  year: "Año", closed_on: "Cerrado el", proc_closed_short: "archivado", process: "Proceso", choose_property: "Elija el proceso...",
  qt_help: "Las teclas 1 a 9 eligen el documento, Intro lo archiva y abre el siguiente.", inbox_only: "Solo los archivos de", inbox_show_all: "Ver toda la bandeja",
  back_to_proc: "Volver al proceso", inbox_empty_proc: "No hay archivos pendientes para este proceso.",
  ask_proc_title: "{n} archivo(s) recibido(s). ¿Para qué proceso son?", ask_proc_help: "Elija el proceso y todos los archivos van con él. Después solo falta el tipo de cada documento.",
  ask_proc_found: "{n} reconocido(s)", ask_proc_mixed: "Varios procesos: decidir uno a uno",
  task_overdue_n: "tarea(s) atrasada(s)", deed_in: "Escritura en {n} días", deed: "Escritura", late_days: "{n} días de retraso", today: "hoy", in_days: "en {n} días",
  docs_short: "documentos", tasks_short: "tareas", commission: "Comisión", commission_ph: "5% o importe",
  proc_done: "Terminado", proc_withdrawn: "Retirado", stage_next: "Avanzar", proc_close: "Cerrar y archivar", proc_reopen: "Reabrir",
  stage_set_here: "Poner el proceso en esta etapa", stage_current: "Etapa actual", stage_no_docs: "Esta etapa no pide documentos.", tasks: "Tareas", due: "Plazo",
  no_tasks: "Sin tareas en esta etapa.", task_add_ph: "Nueva tarea e Intro", photos: "Fotos",
  proc_drop: "Suelte aquí los documentos de este proceso", proc_drop_help: "Quedan vinculados a este proceso al momento. Solo falta el tipo de cada uno.",
  proc_sort_n: "Archivar {n} archivo(s)", people: "Personas",
  role_owner: "Propietario", role_buyer: "Comprador", role_tenant: "Inquilino", role_notary: "Notario", role_bank: "Banco", role_lawyer: "Abogado", role_other: "Otro",
  no_people: "Aún sin personas vinculadas.", no_people_all: "Aún no hay personas.", person_add: "Vincular persona", person_role: "Papel en el proceso", person_existing: "Persona ya registrada",
  key_dates: "Fechas", cpcv_date: "Fecha del CPCV", deed_date: "Fecha de la escritura", mediation_until: "Contrato de mediación válido hasta",
  notes: "Notas", note_ph: "Qué pasó, qué se acordó...", note_add: "Añadir nota",
  proc_withdraw: "Retirar el proceso", stage_moved: "Proceso en {s}", proc_withdraw_q: "¿Retirar este proceso? Su carpeta pasa al Archivo y deja de dar avisos. Se puede reabrir.",
  proc_close_q: "¿Cerrar y archivar este proceso? Su carpeta pasa al Archivo con el dosier final en zip. Se puede reabrir.",
  proc_close_open: "Atención: faltan {d} documento(s) y hay {t} tarea(s) por hacer.", proc_archived: "Proceso archivado",
  proc_reopen_q: "¿Reabrir este proceso? Su carpeta vuelve a Procesos.", task_del_q: "¿Borrar esta tarea?",
  proc_old_help: "Para un proceso que ya avanzó o terminó: elija la etapa a la que llegó. Las tareas de las etapas anteriores quedan hechas.",
  stage_reached: "Etapa alcanzada", stage_start: "Etapa inicial", closed_none: "Aún no hay procesos archivados.", user_now: "Trabajando: {u}",
  set_users: "Quién trabaja en el programa", set_users_ph: "Por ejemplo: Rui, Marta", set_users_help: "Con nombres aquí, la barra superior pregunta quién trabaja, y cada tarea, nota y documento guarda el nombre.",
  set_stages: "Etapas", set_stages_help: "Los documentos que pide cada etapa y las tareas con que empieza. Las tareas cambiadas valen para los procesos nuevos.",
  set_stage_docs: "Documentos pedidos", set_stage_tasks: "Tareas (una por línea)", set_stages_default: "Volver a las etapas iniciales", set_stages_default_q: "¿Volver a los documentos y tareas iniciales de todas las etapas?",
  h_property_created: "Proceso creado", h_property_edited: "Datos cambiados", h_stage: "Etapa", h_archived: "Archivado", h_reopened: "Reabierto", h_task_done: "Tarea hecha",
  h_task_undone: "Tarea reabierta", h_task_added: "Tarea nueva", h_task_deleted: "Tarea borrada", h_person_linked: "Persona vinculada", h_person_unlinked: "Persona desvinculada",
  h_dossier_exported: "Dosier exportado",
  err_stage: "Esta etapa no existe para este tipo de operación.", err_archived: "El proceso está archivado. Reábralo primero.", err_folder_exists: "Ya existe una carpeta con este nombre allí.",
  err_task_title: "Escriba la tarea.", err_note_empty: "Escriba la nota.", err_person_name: "Escriba el nombre.", err_person_tax_used: "Ya existe una persona con este NIF.",
  err_person_linked: "Esta persona está vinculada a procesos y no se puede borrar.",
  prop_delete: "Borrar este proceso", prop_delete_q: "¿Borrar este proceso? No tiene documentos.", arch_all_props: "Todos los procesos",
  err_prop_has_docs: "Este proceso tiene documentos y no se puede borrar. Retírelo en su lugar.",
  prop_form_help: "Con el artículo y el número registral el programa reconoce solo los documentos de este inmueble. La referencia y la dirección dan nombre a la carpeta del proceso.",
  exp_props_note: "Solo las facturas van al gestor. Los documentos de los procesos salen en el dosier zip de cada proceso."
});

// V2.1: the review screen of one process
Object.assign(T.pt, {
  auto_done: "feito ao arquivar",
  reading_one: "A ler...",
  sort_title: "Por arquivar", sort_help: "O programa leu cada ficheiro e pôs no sítio o que reconheceu. Selecione os que faltam (Ctrl ou Shift para vários) e clique na linha certa, ou arraste. Duplo clique abre o ficheiro grande.",
  sort_file_all: "Arquivar tudo ({n})", sort_unknown_h: "Por identificar", sort_none_unknown: "Tudo identificado. Confira as linhas à direita e arquive.",
  sort_selected: "{n} selecionado(s): clique na linha onde ficam.", sort_clear: "Limpar seleção", sort_common: "Em todas as etapas",
  sort_empty: "Não há ficheiros por arquivar neste processo.", sort_unknown: "Por identificar", sort_nodate: "sem data", sort_unassign: "Voltar a por identificar",
  sort_undo: "Arrumação", sort_nodate_q: "{n} documento(s) sem data de emissão. Usar a data de hoje? Pode corrigir depois no separador Documentos.",
  sort_all_done: "Tudo arquivado neste processo.", fam_invoice_one: "Fatura", waiting_n: "{n} por arquivar",
  stage_done: "{s}: todos os documentos e tarefas estão feitos.", proc_waiting: "{n} ficheiro(s) à espera de ser arquivados neste processo.", proc_sort_open: "Arrumar agora",
  bulk_type: "Documento para os marcados", bulk_type_done: "{n} ficheiro(s): {t}"
});
Object.assign(T.en, {
  auto_done: "done on filing",
  reading_one: "Reading...",
  sort_title: "To file", sort_help: "The program read every file and placed what it recognised. Select the rest (Ctrl or Shift for several) and click the right line, or drag. Double click opens the file large.",
  sort_file_all: "File all ({n})", sort_unknown_h: "Not identified", sort_none_unknown: "Everything identified. Check the lines on the right and file.",
  sort_selected: "{n} selected: click the line they belong to.", sort_clear: "Clear selection", sort_common: "Every stage",
  sort_empty: "No files waiting for this process.", sort_unknown: "Not identified", sort_nodate: "no date", sort_unassign: "Back to not identified",
  sort_undo: "Sorting", sort_nodate_q: "{n} document(s) have no issue date. Use today's date? It can be corrected later in the Documents tab.",
  sort_all_done: "Everything filed for this process.", fam_invoice_one: "Invoice", waiting_n: "{n} to file",
  stage_done: "{s}: every document and task is done.", proc_waiting: "{n} file(s) waiting to be filed in this process.", proc_sort_open: "Sort now",
  bulk_type: "Document for the ticked files", bulk_type_done: "{n} file(s): {t}"
});
Object.assign(T.fr, {
  auto_done: "fait au classement",
  reading_one: "Lecture...",
  sort_title: "À classer", sort_help: "Le programme a lu chaque fichier et placé ce qu'il a reconnu. Sélectionnez le reste (Ctrl ou Maj pour plusieurs) et cliquez sur la bonne ligne, ou glissez. Double clic ouvre le fichier en grand.",
  sort_file_all: "Tout classer ({n})", sort_unknown_h: "Non identifiés", sort_none_unknown: "Tout est identifié. Vérifiez les lignes à droite et classez.",
  sort_selected: "{n} sélectionné(s) : cliquez sur leur ligne.", sort_clear: "Effacer la sélection", sort_common: "Toutes les étapes",
  sort_empty: "Aucun fichier en attente pour ce dossier.", sort_unknown: "Non identifié", sort_nodate: "sans date", sort_unassign: "Remettre en non identifiés",
  sort_undo: "Tri", sort_nodate_q: "{n} document(s) sans date d'émission. Utiliser la date du jour ? Elle se corrige ensuite dans l'onglet Documents.",
  sort_all_done: "Tout est classé pour ce dossier.", fam_invoice_one: "Facture", waiting_n: "{n} à classer",
  stage_done: "{s} : tous les documents et tâches sont faits.", proc_waiting: "{n} fichier(s) en attente d'être classés dans ce dossier.", proc_sort_open: "Trier maintenant",
  bulk_type: "Document pour les fichiers cochés", bulk_type_done: "{n} fichier(s) : {t}"
});
Object.assign(T.es, {
  auto_done: "hecho al archivar",
  reading_one: "Leyendo...",
  sort_title: "Por archivar", sort_help: "El programa leyó cada archivo y colocó lo que reconoció. Seleccione el resto (Ctrl o Mayús para varios) y pulse la línea correcta, o arrastre. Doble clic abre el archivo en grande.",
  sort_file_all: "Archivar todo ({n})", sort_unknown_h: "Sin identificar", sort_none_unknown: "Todo identificado. Revise las líneas de la derecha y archive.",
  sort_selected: "{n} seleccionado(s): pulse la línea donde van.", sort_clear: "Borrar selección", sort_common: "En todas las etapas",
  sort_empty: "No hay archivos pendientes en este proceso.", sort_unknown: "Sin identificar", sort_nodate: "sin fecha", sort_unassign: "Volver a sin identificar",
  sort_undo: "Ordenación", sort_nodate_q: "{n} documento(s) sin fecha de emisión. ¿Usar la fecha de hoy? Se puede corregir luego en la pestaña Documentos.",
  sort_all_done: "Todo archivado en este proceso.", fam_invoice_one: "Factura", waiting_n: "{n} por archivar",
  stage_done: "{s}: todos los documentos y tareas están hechos.", proc_waiting: "{n} archivo(s) esperando ser archivados en este proceso.", proc_sort_open: "Ordenar ahora",
  bulk_type: "Documento para los marcados", bulk_type_done: "{n} archivo(s): {t}"
});
/* V2.1.1 */
Object.assign(T.pt, {
  sort_help: "O programa leu cada ficheiro e pôs no sítio o que reconheceu. Um clique mostra o ficheiro à esquerda, duplo clique abre-o em grande com todos os campos. Selecione os que faltam (Ctrl ou Shift para vários) e clique na linha certa, ou arraste.",
  sort_pv_hint: "Duplo clique para abrir em grande", sort_pv_none: "Clique num ficheiro para o ver aqui.",
  inbox_hint: "Um clique numa linha mostra o ficheiro à direita, duplo clique abre-o em grande. Ctrl ou Shift com clique marca várias linhas. Corrija o que estiver a vermelho e arquive tudo de uma vez.",
  scope_q: "Há {n} ficheiros marcados. Aplicar esta escolha só a este ficheiro ou a todos os marcados?", scope_all: "Todos os marcados ({n})", scope_one: "Só este ficheiro", scope_undo: "Escolha nos marcados",
  arch_waiting: "Ainda há {n} ficheiro(s) à espera de ser arquivados neste processo. Arquive-os antes ou depois de fechar."
});
Object.assign(T.en, {
  sort_help: "The program read every file and placed what it recognised. One click shows the file on the left, a double click opens it large with every field. Select the rest (Ctrl or Shift for several) and click the right line, or drag.",
  sort_pv_hint: "Double click to open it large", sort_pv_none: "Click a file to see it here.",
  inbox_hint: "One click on a line shows the file on the right, a double click opens it large. Ctrl or Shift click ticks several lines. Fix what is marked in red, then file them all at once.",
  scope_q: "{n} files are ticked. Apply this choice to this file only, or to all the ticked files?", scope_all: "All ticked files ({n})", scope_one: "This file only", scope_undo: "Choice on the ticked files",
  arch_waiting: "{n} file(s) are still waiting to be filed in this process. File them before or after closing."
});
Object.assign(T.fr, {
  sort_help: "Le programme a lu chaque fichier et placé ce qu'il a reconnu. Un clic montre le fichier à gauche, un double clic l'ouvre en grand avec tous les champs. Sélectionnez le reste (Ctrl ou Maj pour plusieurs) et cliquez sur la bonne ligne, ou glissez.",
  sort_pv_hint: "Double clic pour l'ouvrir en grand", sort_pv_none: "Cliquez sur un fichier pour le voir ici.",
  inbox_hint: "Un clic sur une ligne montre le fichier à droite, un double clic l'ouvre en grand. Ctrl ou Maj avec un clic coche plusieurs lignes. Corrigez ce qui est en rouge, puis classez tout d'un coup.",
  scope_q: "{n} fichiers sont cochés. Appliquer ce choix à ce fichier seulement ou à tous les fichiers cochés ?", scope_all: "Tous les cochés ({n})", scope_one: "Ce fichier seulement", scope_undo: "Choix sur les cochés",
  arch_waiting: "{n} fichier(s) attendent encore d'être classés dans ce dossier. Classez-les avant ou après la clôture."
});
Object.assign(T.es, {
  sort_help: "El programa leyó cada archivo y colocó lo que reconoció. Un clic muestra el archivo a la izquierda, doble clic lo abre en grande con todos los campos. Seleccione el resto (Ctrl o Mayús para varios) y pulse la línea correcta, o arrastre.",
  sort_pv_hint: "Doble clic para abrirlo en grande", sort_pv_none: "Pulse un archivo para verlo aquí.",
  inbox_hint: "Un clic en una línea muestra el archivo a la derecha, doble clic lo abre en grande. Ctrl o Mayús con clic marca varias líneas. Corrija lo que esté en rojo y archívelo todo de una vez.",
  scope_q: "Hay {n} archivos marcados. ¿Aplicar esta elección solo a este archivo o a todos los marcados?", scope_all: "Todos los marcados ({n})", scope_one: "Solo este archivo", scope_undo: "Elección en los marcados",
  arch_waiting: "Aún hay {n} archivo(s) esperando ser archivados en este proceso. Archívelos antes o después de cerrar."
});
/* V2.1.2 */
Object.assign(T.pt, {date_auto_tip: "Data do ficheiro: não foi lida no documento. Pode corrigir.", date_auto_short: "do ficheiro",
  date_auto_help: "Data do ficheiro, não lida no documento. Escreva a data de emissão para o programa calcular a validade."});
Object.assign(T.en, {date_auto_tip: "File date: not read from the document. You can correct it.", date_auto_short: "file date",
  date_auto_help: "File date, not read from the document. Type the issue date and the program works out the valid-until date."});
Object.assign(T.fr, {date_auto_tip: "Date du fichier : pas lue dans le document. Vous pouvez la corriger.", date_auto_short: "date du fichier",
  date_auto_help: "Date du fichier, pas lue dans le document. Tapez la date d'émission pour que le programme calcule la validité."});
Object.assign(T.es, {date_auto_tip: "Fecha del archivo: no se leyó en el documento. Puede corregirla.", date_auto_short: "del archivo",
  date_auto_help: "Fecha del archivo, no leída en el documento. Escriba la fecha de emisión para que el programa calcule la validez."});
/* V2.2.0 */
Object.assign(T.pt, {
  tab_procs: "Processos", procs_open: "Ativos", procs_closed: "Fechados", board_search2: "Procurar referência, morada, proprietário, artigo, ano",
  procs_none_q: "Nenhum processo encontrado.", back_inbox: "Voltar",
  orph_n: "{n} ficheiro(s) sem processo", orph_help: "O programa não conseguiu dizer a que processo pertencem.", orph_go: "Escolher o processo",
  orph_title: "Ficheiros sem processo", orph_page_help: "Selecione os ficheiros (Ctrl ou Shift para vários) e clique no processo a que pertencem, ou arraste-os. Depois cada processo mostra os seus em \"Por arquivar\". Um clique mostra o ficheiro, duplo clique abre-o em grande.",
  orph_files: "Ficheiros", orph_to: "Para o processo", orph_selected: "{n} selecionado(s): clique no processo.", orph_pick_first: "Selecione primeiro os ficheiros à esquerda.",
  orph_done: "{n} ficheiro(s) para {p}", orph_undo: "Processo dos ficheiros", orph_empty: "Todos os ficheiros têm processo.", reading_n: "A ler {n} ficheiro(s)...",
  pv_open_app: "Abrir no programa", pv_save: "Guardar cópia", pv_print: "Imprimir", pv_go_proc: "Abrir o processo", pv_printing: "Enviado para a impressora.", saved_to: "Guardado em {p}",
  docs_search: "Procurar: tipo, processo, pessoa, número, nome do ficheiro ou palavras dentro do documento", col_people: "Pessoas", col_number_iss: "Número | emissor",
  export_list: "Exportar esta lista (ZIP)", export_sel: "Exportar selecionados (ZIP)", n_selected: "{n} selecionado(s)", zip_done: "{n} documento(s) no ZIP",
  all: "Todos", all_people: "Todas as pessoas", no_docs_q: "Nada encontrado. Experimente outra palavra ou tire um filtro.",
  export_person: "Exportar documentos (ZIP)", pp_mine: "Documento desta pessoa", pp_no_docs: "Nenhum documento.", pp_no_procs: "Não está em nenhum processo.",
  pp_help: "Os documentos desta pessoa (identificação e os que têm o nome ou o NIF dela) aparecem primeiro, com o ponto verde. Clique para ver, setas para passar ao seguinte.",
  stage_auto: "{r} passou para {s}"
});
Object.assign(T.en, {
  tab_procs: "Processes", procs_open: "Active", procs_closed: "Closed", board_search2: "Search reference, address, owner, article, year",
  procs_none_q: "No process found.", back_inbox: "Back",
  orph_n: "{n} file(s) without a process", orph_help: "The program could not tell which process they belong to.", orph_go: "Choose the process",
  orph_title: "Files without a process", orph_page_help: "Select the files (Ctrl or Shift for several) and click the process they belong to, or drag them. Each process then shows its own in \"To file\". One click shows a file, a double click opens it large.",
  orph_files: "Files", orph_to: "To the process", orph_selected: "{n} selected: click the process.", orph_pick_first: "First select the files on the left.",
  orph_done: "{n} file(s) to {p}", orph_undo: "Process of the files", orph_empty: "Every file has a process.", reading_n: "Reading {n} file(s)...",
  pv_open_app: "Open in its program", pv_save: "Save a copy", pv_print: "Print", pv_go_proc: "Open the process", pv_printing: "Sent to the printer.", saved_to: "Saved in {p}",
  docs_search: "Search: type, process, person, number, file name or words inside the document", col_people: "People", col_number_iss: "Number | issuer",
  export_list: "Export this list (ZIP)", export_sel: "Export selected (ZIP)", n_selected: "{n} selected", zip_done: "{n} document(s) in the ZIP",
  all: "All", all_people: "All people", no_docs_q: "Nothing found. Try another word or remove a filter.",
  export_person: "Export documents (ZIP)", pp_mine: "This person's document", pp_no_docs: "No documents.", pp_no_procs: "Not in any process.",
  pp_help: "This person's documents (identification and those with their name or tax number) come first, with the green dot. Click to see, arrows for the next one.",
  stage_auto: "{r} moved to {s}"
});
Object.assign(T.fr, {
  tab_procs: "Dossiers", procs_open: "En cours", procs_closed: "Clôturés", board_search2: "Chercher référence, adresse, propriétaire, article, année",
  procs_none_q: "Aucun dossier trouvé.", back_inbox: "Retour",
  orph_n: "{n} fichier(s) sans dossier", orph_help: "Le programme n'a pas pu dire à quel dossier ils appartiennent.", orph_go: "Choisir le dossier",
  orph_title: "Fichiers sans dossier", orph_page_help: "Sélectionnez les fichiers (Ctrl ou Maj pour plusieurs) et cliquez sur leur dossier, ou glissez-les. Chaque dossier montre ensuite les siens dans « À classer ». Un clic montre un fichier, un double clic l'ouvre en grand.",
  orph_files: "Fichiers", orph_to: "Vers le dossier", orph_selected: "{n} sélectionné(s) : cliquez sur le dossier.", orph_pick_first: "Sélectionnez d'abord les fichiers à gauche.",
  orph_done: "{n} fichier(s) vers {p}", orph_undo: "Dossier des fichiers", orph_empty: "Chaque fichier a un dossier.", reading_n: "Lecture de {n} fichier(s)...",
  pv_open_app: "Ouvrir dans son programme", pv_save: "Enregistrer une copie", pv_print: "Imprimer", pv_go_proc: "Ouvrir le dossier", pv_printing: "Envoyé à l'imprimante.", saved_to: "Enregistré dans {p}",
  docs_search: "Chercher : type, dossier, personne, numéro, nom du fichier ou mots dans le document", col_people: "Personnes", col_number_iss: "Numéro | émetteur",
  export_list: "Exporter cette liste (ZIP)", export_sel: "Exporter la sélection (ZIP)", n_selected: "{n} sélectionné(s)", zip_done: "{n} document(s) dans le ZIP",
  all: "Tous", all_people: "Toutes les personnes", no_docs_q: "Rien trouvé. Essayez un autre mot ou enlevez un filtre.",
  export_person: "Exporter les documents (ZIP)", pp_mine: "Document de cette personne", pp_no_docs: "Aucun document.", pp_no_procs: "Dans aucun dossier.",
  pp_help: "Les documents de cette personne (pièce d'identité et ceux qui portent son nom ou son numéro fiscal) viennent en premier, avec le point vert. Cliquez pour voir, flèches pour le suivant.",
  stage_auto: "{r} est passé à {s}"
});
Object.assign(T.es, {
  tab_procs: "Procesos", procs_open: "Activos", procs_closed: "Cerrados", board_search2: "Buscar referencia, dirección, propietario, artículo, año",
  procs_none_q: "Ningún proceso encontrado.", back_inbox: "Volver",
  orph_n: "{n} archivo(s) sin proceso", orph_help: "El programa no pudo decir a qué proceso pertenecen.", orph_go: "Elegir el proceso",
  orph_title: "Archivos sin proceso", orph_page_help: "Seleccione los archivos (Ctrl o Mayús para varios) y pulse el proceso al que pertenecen, o arrástrelos. Cada proceso muestra luego los suyos en \"Por archivar\". Un clic muestra el archivo, doble clic lo abre en grande.",
  orph_files: "Archivos", orph_to: "Al proceso", orph_selected: "{n} seleccionado(s): pulse el proceso.", orph_pick_first: "Seleccione primero los archivos a la izquierda.",
  orph_done: "{n} archivo(s) a {p}", orph_undo: "Proceso de los archivos", orph_empty: "Todos los archivos tienen proceso.", reading_n: "Leyendo {n} archivo(s)...",
  pv_open_app: "Abrir en su programa", pv_save: "Guardar copia", pv_print: "Imprimir", pv_go_proc: "Abrir el proceso", pv_printing: "Enviado a la impresora.", saved_to: "Guardado en {p}",
  docs_search: "Buscar: tipo, proceso, persona, número, nombre del archivo o palabras dentro del documento", col_people: "Personas", col_number_iss: "Número | emisor",
  export_list: "Exportar esta lista (ZIP)", export_sel: "Exportar seleccionados (ZIP)", n_selected: "{n} seleccionado(s)", zip_done: "{n} documento(s) en el ZIP",
  all: "Todos", all_people: "Todas las personas", no_docs_q: "No se encontró nada. Pruebe otra palabra o quite un filtro.",
  export_person: "Exportar documentos (ZIP)", pp_mine: "Documento de esta persona", pp_no_docs: "Ningún documento.", pp_no_procs: "No está en ningún proceso.",
  pp_help: "Los documentos de esta persona (identificación y los que llevan su nombre o NIF) aparecen primero, con el punto verde. Pulse para ver, flechas para el siguiente.",
  stage_auto: "{r} pasó a {s}"
});
Object.assign(T.pt, {pp_search: "Procurar nos documentos"}); Object.assign(T.en, {pp_search: "Search the documents"});
Object.assign(T.fr, {pp_search: "Chercher dans les documents"}); Object.assign(T.es, {pp_search: "Buscar en los documentos"});
Object.assign(T.pt, {set_agency: "A sua empresa"}); Object.assign(T.en, {set_agency: "Your company"});
Object.assign(T.fr, {set_agency: "Votre entreprise"}); Object.assign(T.es, {set_agency: "Su empresa"});
/* V3.0 */
Object.assign(T.pt, {
  tab_queue: "Por identificar", tab_ids: "Identificação", tab_expenses: "Despesas",
  queue_n: "{n} ficheiro(s) por identificar", queue_n_short: "{n} por identificar", queue_help: "O programa arquivou sozinho o que reconheceu. Estes precisam de uma resposta sua.",
  queue_open: "Identificar agora", queue_all: "Todos", queue_noproc: "Sem processo", queue_empty: "Nada por identificar.",
  queue_empty_help: "Largue ficheiros ou uma pasta em qualquer sítio da janela. O que o programa reconhecer é arquivado sozinho; o resto aparece aqui.",
  queue_page_help: "Escolha o processo e o documento, Enter arquiva e passa ao seguinte. Ctrl ou Shift na fila em baixo para vários.",
  queue_what: "Que documento é?", queue_many: "{n} ficheiros selecionados", queue_many_h: "{n} ficheiros selecionados: a escolha vale para todos",
  queue_file_n: "Arquivar {n}", queue_need: "Falta escolher o processo ou o documento.", queue_more_fields: "Ver em grande com todos os campos",
  optional: "opcional", read_ocr: "lido de uma digitalização", split_pages: "Separar páginas ({n})", split_title: "Separar este PDF",
  split_help: "Este PDF tem {n} páginas. Escreva que páginas formam cada documento, por exemplo 1-2, 3, 4-5. Vazio: uma página por ficheiro.",
  split_go: "Separar", split_done: "{n} ficheiro(s) novos para identificar.",
  filed_auto_n: "arquivado(s) automaticamente", left_to_identify: "{n} por identificar",
  stage_past: "Concluída", stage_later: "Mais tarde", stage_change: "Mudar etapa...", stage_change_q: "Passar o processo para \"{s}\"?",
  all_done_close: "Tudo feito nesta etapa final. Pode fechar e arquivar o processo.",
  proc_waiting2: "{n} ficheiro(s) deste processo à espera de identificação.", proc_drop_help2: "O que o programa reconhece é arquivado logo no sítio certo.",
  add_this: "Juntar", add_newer: "Juntar novo", add_photos: "Juntar fotografias", no_photos: "Ainda não há fotografias.", no_ids: "Ainda não há documentos de identificação.",
  comm_expected: "Comissão prevista", exp_result: "Fica", exp_cat: "Tipo", exp_supplier: "Fornecedor", exp_amount: "Valor", exp_receipt: "Recibo",
  exp_see: "ver", exp_sent: "no Invoice Archive", exp_no_receipt: "sem recibo", exp_none: "Ainda não há despesas neste processo.", exp_new: "Nova despesa",
  exp_add: "Guardar despesa", exp_add_file: "Guardar com recibo...", exp_drop_help: "Uma fatura de fornecedor largada no processo também vira despesa sozinha.",
  exp_xlsx: "Exportar para Excel", exp_send_n: "Enviar {n} recibo(s) para o Invoice Archive", exp_sent_n: "{n} recibo(s) copiados para o Invoice Archive.",
  exp_del_q: "Apagar esta despesa? O recibo fica arquivado.", exp_ia_where: "Recibos para o Invoice Archive vão para: {p}",
  exp_ia_none: "Invoice Archive não encontrado neste computador. Pode indicar a pasta de entrada dele em Definições.", err_amount: "Escreva o valor.",
  err_ia_missing: "A pasta de entrada do Invoice Archive não está definida.", err_ia_copy: "Não foi possível copiar para o Invoice Archive.",
  err_split_pdf: "Só PDFs podem ser separados.", err_split_parts: "Páginas mal escritas. Exemplo: 1-2, 3",
  pv_fix: "Corrigir", set_filing: "Arquivar e Invoice Archive", set_auto_file: "Arquivar sozinho o que o programa reconhece com certeza",
  set_auto_file_help: "Desligado: tudo passa por Por identificar.", set_ia_inbox: "Pasta de entrada do Invoice Archive", set_ia_none: "não encontrada",
  set_ia_found: "Em uso: {p}", set_ia_none_help: "Não encontrado neste computador. Escolha a pasta de entrada do Invoice Archive para enviar recibos.",
  set_ia_auto: "Enviar cada recibo de despesa para o Invoice Archive ao arquivar"
});
Object.assign(T.en, {
  tab_queue: "To identify", tab_ids: "Identification", tab_expenses: "Expenses",
  queue_n: "{n} file(s) to identify", queue_n_short: "{n} to identify", queue_help: "The program filed what it recognised by itself. These need an answer from you.",
  queue_open: "Identify now", queue_all: "All", queue_noproc: "No process", queue_empty: "Nothing to identify.",
  queue_empty_help: "Drop files or a folder anywhere on the window. What the program recognises is filed by itself; the rest shows here.",
  queue_page_help: "Choose the process and the document, Enter files it and goes to the next one. Ctrl or Shift in the strip below for several.",
  queue_what: "Which document is it?", queue_many: "{n} files selected", queue_many_h: "{n} files selected: the choice applies to all",
  queue_file_n: "File {n}", queue_need: "Choose the process and the document first.", queue_more_fields: "See it large with every field",
  optional: "optional", read_ocr: "read from a scan", split_pages: "Split pages ({n})", split_title: "Split this PDF",
  split_help: "This PDF has {n} pages. Type which pages make each document, for example 1-2, 3, 4-5. Empty: one page per file.",
  split_go: "Split", split_done: "{n} new file(s) to identify.",
  filed_auto_n: "filed automatically", left_to_identify: "{n} to identify",
  stage_past: "Done", stage_later: "Later", stage_change: "Change stage...", stage_change_q: "Move the process to \"{s}\"?",
  all_done_close: "Everything is done in this last stage. You can close and archive the process.",
  proc_waiting2: "{n} file(s) of this process waiting to be identified.", proc_drop_help2: "What the program recognises is filed in the right place at once.",
  add_this: "Add", add_newer: "Add newer", add_photos: "Add photos", no_photos: "No photos yet.", no_ids: "No identification documents yet.",
  comm_expected: "Expected commission", exp_result: "Left", exp_cat: "Kind", exp_supplier: "Supplier", exp_amount: "Amount", exp_receipt: "Receipt",
  exp_see: "see", exp_sent: "in Invoice Archive", exp_no_receipt: "no receipt", exp_none: "No expenses in this process yet.", exp_new: "New expense",
  exp_add: "Save expense", exp_add_file: "Save with receipt...", exp_drop_help: "A supplier invoice dropped in the process becomes an expense by itself too.",
  exp_xlsx: "Export to Excel", exp_send_n: "Send {n} receipt(s) to Invoice Archive", exp_sent_n: "{n} receipt(s) copied to Invoice Archive.",
  exp_del_q: "Delete this expense? The receipt stays filed.", exp_ia_where: "Receipts for Invoice Archive go to: {p}",
  exp_ia_none: "Invoice Archive not found on this computer. You can set its inbox folder in Settings.", err_amount: "Type the amount.",
  err_ia_missing: "Invoice Archive's inbox folder is not set.", err_ia_copy: "Could not copy to Invoice Archive.",
  err_split_pdf: "Only PDFs can be split.", err_split_parts: "Pages not understood. Example: 1-2, 3",
  pv_fix: "Correct", set_filing: "Filing and Invoice Archive", set_auto_file: "File by itself what the program recognises for sure",
  set_auto_file_help: "Off: everything goes through To identify.", set_ia_inbox: "Invoice Archive inbox folder", set_ia_none: "not found",
  set_ia_found: "In use: {p}", set_ia_none_help: "Not found on this computer. Choose Invoice Archive's inbox folder to send receipts.",
  set_ia_auto: "Send every expense receipt to Invoice Archive when it is filed"
});
Object.assign(T.fr, {
  tab_queue: "À identifier", tab_ids: "Identité", tab_expenses: "Dépenses",
  queue_n: "{n} fichier(s) à identifier", queue_n_short: "{n} à identifier", queue_help: "Le programme a classé seul ce qu'il a reconnu. Ceux-ci attendent votre réponse.",
  queue_open: "Identifier maintenant", queue_all: "Tous", queue_noproc: "Sans dossier", queue_empty: "Rien à identifier.",
  queue_empty_help: "Déposez des fichiers ou un dossier n'importe où sur la fenêtre. Ce que le programme reconnaît est classé seul ; le reste apparaît ici.",
  queue_page_help: "Choisissez le dossier et le document, Entrée classe et passe au suivant. Ctrl ou Maj dans la bande du bas pour plusieurs.",
  queue_what: "Quel document est-ce ?", queue_many: "{n} fichiers sélectionnés", queue_many_h: "{n} fichiers sélectionnés : le choix vaut pour tous",
  queue_file_n: "Classer {n}", queue_need: "Choisissez d'abord le dossier et le document.", queue_more_fields: "Voir en grand avec tous les champs",
  optional: "facultatif", read_ocr: "lu sur un scan", split_pages: "Séparer les pages ({n})", split_title: "Séparer ce PDF",
  split_help: "Ce PDF a {n} pages. Indiquez quelles pages forment chaque document, par exemple 1-2, 3, 4-5. Vide : une page par fichier.",
  split_go: "Séparer", split_done: "{n} nouveau(x) fichier(s) à identifier.",
  filed_auto_n: "classé(s) automatiquement", left_to_identify: "{n} à identifier",
  stage_past: "Terminée", stage_later: "Plus tard", stage_change: "Changer d'étape...", stage_change_q: "Passer le dossier à « {s} » ?",
  all_done_close: "Tout est fait dans cette dernière étape. Vous pouvez clôturer et archiver le dossier.",
  proc_waiting2: "{n} fichier(s) de ce dossier en attente d'identification.", proc_drop_help2: "Ce que le programme reconnaît est classé tout de suite au bon endroit.",
  add_this: "Ajouter", add_newer: "Ajouter plus récent", add_photos: "Ajouter des photos", no_photos: "Pas encore de photos.", no_ids: "Pas encore de pièces d'identité.",
  comm_expected: "Commission prévue", exp_result: "Reste", exp_cat: "Type", exp_supplier: "Fournisseur", exp_amount: "Montant", exp_receipt: "Reçu",
  exp_see: "voir", exp_sent: "dans Invoice Archive", exp_no_receipt: "sans reçu", exp_none: "Pas encore de dépenses dans ce dossier.", exp_new: "Nouvelle dépense",
  exp_add: "Enregistrer la dépense", exp_add_file: "Enregistrer avec reçu...", exp_drop_help: "Une facture fournisseur déposée dans le dossier devient aussi une dépense toute seule.",
  exp_xlsx: "Exporter vers Excel", exp_send_n: "Envoyer {n} reçu(s) à Invoice Archive", exp_sent_n: "{n} reçu(s) copiés dans Invoice Archive.",
  exp_del_q: "Supprimer cette dépense ? Le reçu reste classé.", exp_ia_where: "Les reçus pour Invoice Archive vont dans : {p}",
  exp_ia_none: "Invoice Archive introuvable sur cet ordinateur. Vous pouvez indiquer son dossier d'entrée dans Réglages.", err_amount: "Indiquez le montant.",
  err_ia_missing: "Le dossier d'entrée d'Invoice Archive n'est pas défini.", err_ia_copy: "Copie vers Invoice Archive impossible.",
  err_split_pdf: "Seuls les PDF peuvent être séparés.", err_split_parts: "Pages non comprises. Exemple : 1-2, 3",
  pv_fix: "Corriger", set_filing: "Classement et Invoice Archive", set_auto_file: "Classer seul ce que le programme reconnaît avec certitude",
  set_auto_file_help: "Désactivé : tout passe par À identifier.", set_ia_inbox: "Dossier d'entrée d'Invoice Archive", set_ia_none: "introuvable",
  set_ia_found: "Utilisé : {p}", set_ia_none_help: "Introuvable sur cet ordinateur. Choisissez le dossier d'entrée d'Invoice Archive pour envoyer les reçus.",
  set_ia_auto: "Envoyer chaque reçu de dépense à Invoice Archive au classement"
});
Object.assign(T.es, {
  tab_queue: "Por identificar", tab_ids: "Identificación", tab_expenses: "Gastos",
  queue_n: "{n} archivo(s) por identificar", queue_n_short: "{n} por identificar", queue_help: "El programa archivó solo lo que reconoció. Estos necesitan una respuesta suya.",
  queue_open: "Identificar ahora", queue_all: "Todos", queue_noproc: "Sin proceso", queue_empty: "Nada por identificar.",
  queue_empty_help: "Suelte archivos o una carpeta en cualquier parte de la ventana. Lo que el programa reconoce se archiva solo; el resto aparece aquí.",
  queue_page_help: "Elija el proceso y el documento, Enter lo archiva y pasa al siguiente. Ctrl o Mayús en la tira de abajo para varios.",
  queue_what: "¿Qué documento es?", queue_many: "{n} archivos seleccionados", queue_many_h: "{n} archivos seleccionados: la elección vale para todos",
  queue_file_n: "Archivar {n}", queue_need: "Elija primero el proceso y el documento.", queue_more_fields: "Verlo en grande con todos los campos",
  optional: "opcional", read_ocr: "leído de un escaneo", split_pages: "Separar páginas ({n})", split_title: "Separar este PDF",
  split_help: "Este PDF tiene {n} páginas. Escriba qué páginas forman cada documento, por ejemplo 1-2, 3, 4-5. Vacío: una página por archivo.",
  split_go: "Separar", split_done: "{n} archivo(s) nuevos por identificar.",
  filed_auto_n: "archivado(s) automáticamente", left_to_identify: "{n} por identificar",
  stage_past: "Terminada", stage_later: "Más tarde", stage_change: "Cambiar etapa...", stage_change_q: "¿Pasar el proceso a \"{s}\"?",
  all_done_close: "Todo hecho en esta última etapa. Puede cerrar y archivar el proceso.",
  proc_waiting2: "{n} archivo(s) de este proceso esperando identificación.", proc_drop_help2: "Lo que el programa reconoce se archiva enseguida en su sitio.",
  add_this: "Añadir", add_newer: "Añadir más reciente", add_photos: "Añadir fotos", no_photos: "Aún no hay fotos.", no_ids: "Aún no hay documentos de identificación.",
  comm_expected: "Comisión prevista", exp_result: "Queda", exp_cat: "Tipo", exp_supplier: "Proveedor", exp_amount: "Importe", exp_receipt: "Recibo",
  exp_see: "ver", exp_sent: "en Invoice Archive", exp_no_receipt: "sin recibo", exp_none: "Aún no hay gastos en este proceso.", exp_new: "Nuevo gasto",
  exp_add: "Guardar gasto", exp_add_file: "Guardar con recibo...", exp_drop_help: "Una factura de proveedor soltada en el proceso también se convierte en gasto sola.",
  exp_xlsx: "Exportar a Excel", exp_send_n: "Enviar {n} recibo(s) a Invoice Archive", exp_sent_n: "{n} recibo(s) copiados a Invoice Archive.",
  exp_del_q: "¿Borrar este gasto? El recibo queda archivado.", exp_ia_where: "Los recibos para Invoice Archive van a: {p}",
  exp_ia_none: "Invoice Archive no encontrado en este ordenador. Puede indicar su carpeta de entrada en Ajustes.", err_amount: "Escriba el importe.",
  err_ia_missing: "La carpeta de entrada de Invoice Archive no está definida.", err_ia_copy: "No se pudo copiar a Invoice Archive.",
  err_split_pdf: "Solo se pueden separar PDFs.", err_split_parts: "Páginas no entendidas. Ejemplo: 1-2, 3",
  pv_fix: "Corregir", set_filing: "Archivo e Invoice Archive", set_auto_file: "Archivar solo lo que el programa reconoce con seguridad",
  set_auto_file_help: "Desactivado: todo pasa por Por identificar.", set_ia_inbox: "Carpeta de entrada de Invoice Archive", set_ia_none: "no encontrada",
  set_ia_found: "En uso: {p}", set_ia_none_help: "No encontrado en este ordenador. Elija la carpeta de entrada de Invoice Archive para enviar recibos.",
  set_ia_auto: "Enviar cada recibo de gasto a Invoice Archive al archivarlo"
});
Object.assign(T.pt, {h_expense: "Despesa", h_expense_removed: "Despesa apagada", h_expense_sent_ia: "Recibo enviado para o Invoice Archive"});
Object.assign(T.en, {h_expense: "Expense", h_expense_removed: "Expense deleted", h_expense_sent_ia: "Receipt sent to Invoice Archive"});
Object.assign(T.fr, {h_expense: "Dépense", h_expense_removed: "Dépense supprimée", h_expense_sent_ia: "Reçu envoyé à Invoice Archive"});
Object.assign(T.es, {h_expense: "Gasto", h_expense_removed: "Gasto borrado", h_expense_sent_ia: "Recibo enviado a Invoice Archive"});
Object.assign(T.pt, {found_by_sibling: "Veio na mesma digitalização que outro documento deste processo", h_learned: "Número aprendido de um documento", h_inbox_split: "Digitalização separada"});
Object.assign(T.en, {found_by_sibling: "Came in the same scan as another document of this process", h_learned: "Number learned from a document", h_inbox_split: "Scan split"});
Object.assign(T.fr, {found_by_sibling: "Venu dans le même scan qu'un autre document de ce dossier", h_learned: "Numéro appris d'un document", h_inbox_split: "Scan séparé"});
Object.assign(T.es, {found_by_sibling: "Vino en el mismo escaneo que otro documento de este proceso", h_learned: "Número aprendido de un documento", h_inbox_split: "Escaneo separado"});
Object.assign(T.pt, {stage_missing_docs: "Etapa passada com documentos em falta"}); Object.assign(T.en, {stage_missing_docs: "Stage passed with documents missing"});
Object.assign(T.fr, {stage_missing_docs: "Étape passée avec des documents manquants"}); Object.assign(T.es, {stage_missing_docs: "Etapa pasada con documentos que faltan"});
Object.assign(T.pt, {set_ocr: "Leitura de digitalizações", set_ocr_ok: "ativa", set_ocr_no: "indisponível neste computador"});
Object.assign(T.en, {set_ocr: "Reading scans", set_ocr_ok: "on", set_ocr_no: "not available on this computer"});
Object.assign(T.fr, {set_ocr: "Lecture des scans", set_ocr_ok: "active", set_ocr_no: "indisponible sur cet ordinateur"});
Object.assign(T.es, {set_ocr: "Lectura de escaneos", set_ocr_ok: "activa", set_ocr_no: "no disponible en este ordenador"});
/* V3.0.2 */
Object.assign(T.pt, {type_search_ph: "Escreva o documento: certidão, cpcv, planta...", types_all: "Ver todos os tipos", types_hide: "Esconder a lista",
  type_new: "Guardar \"{x}\" como novo tipo de documento", type_new_h: "Novo tipo de documento", type_new_stage: "Em que etapa costuma aparecer?",
  type_any_stage: "Na etapa em que o processo estiver", type_new_help: "Fica disponível para todos os processos. Pode apagá-lo em Definições enquanto não tiver documentos.",
  type_saved: "Novo tipo guardado: {x}", set_custom_types: "Tipos de documento próprios", set_custom_none: "Ainda não criou nenhum.",
  set_custom_help: "Crie-os em Por identificar: escreva o nome e escolha \"Guardar como novo tipo\".", ui_size: "Tamanho no ecrã", ui_size_auto: "Automático",
  ui_size_help: "Automático segue o tamanho da janela. Ctrl + e Ctrl - mudam o tamanho, Ctrl 0 volta ao automático.",
  err_type_name: "Escreva o nome do documento.", err_type_used: "Este tipo tem documentos arquivados e não pode ser apagado."});
Object.assign(T.en, {type_search_ph: "Type the document: certidão, cpcv, floor plan...", types_all: "See every kind", types_hide: "Hide the list",
  type_new: "Save \"{x}\" as a new kind of document", type_new_h: "New kind of document", type_new_stage: "In which stage does it usually come?",
  type_any_stage: "In whatever stage the process is", type_new_help: "It becomes available for every process. You can delete it in Settings while it has no documents.",
  type_saved: "New kind saved: {x}", set_custom_types: "Your own kinds of document", set_custom_none: "None yet.",
  set_custom_help: "Make them in To identify: type the name and choose \"Save as a new kind\".", ui_size: "Size on screen", ui_size_auto: "Automatic",
  ui_size_help: "Automatic follows the size of the window. Ctrl + and Ctrl - change the size, Ctrl 0 goes back to automatic.",
  err_type_name: "Type the name of the document.", err_type_used: "This kind has filed documents and cannot be deleted."});
Object.assign(T.fr, {type_search_ph: "Tapez le document : certidão, cpcv, plan...", types_all: "Voir tous les types", types_hide: "Masquer la liste",
  type_new: "Enregistrer « {x} » comme nouveau type de document", type_new_h: "Nouveau type de document", type_new_stage: "À quelle étape arrive-t-il d'habitude ?",
  type_any_stage: "À l'étape où se trouve le dossier", type_new_help: "Il devient disponible pour tous les dossiers. Vous pouvez le supprimer dans Réglages tant qu'il n'a pas de documents.",
  type_saved: "Nouveau type enregistré : {x}", set_custom_types: "Vos propres types de document", set_custom_none: "Aucun pour l'instant.",
  set_custom_help: "Créez-les dans À identifier : tapez le nom et choisissez « Enregistrer comme nouveau type ».", ui_size: "Taille à l'écran", ui_size_auto: "Automatique",
  ui_size_help: "Automatique suit la taille de la fenêtre. Ctrl + et Ctrl - changent la taille, Ctrl 0 revient à l'automatique.",
  err_type_name: "Tapez le nom du document.", err_type_used: "Ce type a des documents classés et ne peut pas être supprimé."});
Object.assign(T.es, {type_search_ph: "Escriba el documento: certidão, cpcv, plano...", types_all: "Ver todos los tipos", types_hide: "Ocultar la lista",
  type_new: "Guardar \"{x}\" como nuevo tipo de documento", type_new_h: "Nuevo tipo de documento", type_new_stage: "¿En qué etapa suele aparecer?",
  type_any_stage: "En la etapa en que esté el proceso", type_new_help: "Queda disponible para todos los procesos. Puede borrarlo en Ajustes mientras no tenga documentos.",
  type_saved: "Nuevo tipo guardado: {x}", set_custom_types: "Tipos de documento propios", set_custom_none: "Aún no ha creado ninguno.",
  set_custom_help: "Créelos en Por identificar: escriba el nombre y elija \"Guardar como nuevo tipo\".", ui_size: "Tamaño en pantalla", ui_size_auto: "Automático",
  ui_size_help: "Automático sigue el tamaño de la ventana. Ctrl + y Ctrl - cambian el tamaño, Ctrl 0 vuelve al automático.",
  err_type_name: "Escriba el nombre del documento.", err_type_used: "Este tipo tiene documentos archivados y no se puede borrar."});
/* V3.1 */
(function () {
  const SRC = {
    pt: {"company.name": "Empresa: firma", "company.nipc": "Empresa: NIPC", "company.hq": "Empresa: sede", "company.address": "Empresa: morada da loja",
      "company.capital": "Empresa: capital social", "company.registry": "Empresa: registo comercial", "company.ami": "Empresa: licença AMI",
      "company.insurer": "Seguradora", "company.policy": "Apólice n.º", "company.insured_amount": "Montante do seguro", "company.ral": "Entidade de resolução de litígios",
      "company.ral_site": "Sítio da entidade de litígios", "company.manager": "Gerente / quem assina pela mediadora", "company.agent": "Angariador",
      "company.phone": "Empresa: telefone", "company.email": "Empresa: e-mail",
      "owner.name": "Cliente: nome", "owner.tax": "Cliente: NIF", "owner.address": "Cliente: morada", "owner.marital": "Cliente: estado civil",
      "owner.regime": "Cliente: regime de bens", "owner.spouse": "Cliente: cônjuge", "owner.id_number": "Cliente: n.º do documento de identificação",
      "owner.id_valid": "Cliente: validade do documento", "owner.nationality": "Cliente: nacionalidade", "owner.profession": "Cliente: profissão",
      "owner.phone": "Cliente: telefone", "owner.email": "Cliente: e-mail",
      "buyer.name": "Comprador / arrendatário: nome", "buyer.tax": "Comprador / arrendatário: NIF", "buyer.address": "Comprador / arrendatário: morada",
      "buyer.marital": "Comprador / arrendatário: estado civil", "buyer.regime": "Comprador / arrendatário: regime de bens", "buyer.spouse": "Comprador / arrendatário: cônjuge",
      "buyer.id_number": "Comprador / arrendatário: documento de identificação", "buyer.id_valid": "Comprador / arrendatário: validade do documento",
      "buyer.nationality": "Comprador / arrendatário: nacionalidade", "buyer.profession": "Comprador / arrendatário: profissão",
      "buyer.phone": "Comprador / arrendatário: telefone", "buyer.email": "Comprador / arrendatário: e-mail",
      "property.address": "Imóvel: morada", "property.place": "Imóvel: localidade", "property.parish": "Imóvel: freguesia", "property.municipality": "Imóvel: concelho",
      "property.registry_office": "Imóvel: conservatória do registo predial", "property.descricao": "Imóvel: descrição predial n.º", "property.artigo": "Imóvel: artigo matricial",
      "property.license": "Imóvel: licença de utilização", "property.typology": "Imóvel: tipologia", "property.area": "Imóvel: área", "property.type": "Imóvel: tipo",
      "deal.price": "Preço", "deal.price_words": "Preço por extenso", "deal.commission": "Remuneração", "deal.vat": "IVA (%)", "deal.duration": "Prazo do contrato",
      "process.ref": "Referência do processo", "contract.number": "N.º do contrato", "contract.date": "Data", "contract.place": "Local", "manual": "Preencher à mão",
      "check.sale": "Marcar se for venda", "check.rent": "Marcar se for arrendamento", "check.trespasse": "Marcar se for trespasse", "check.exclusive": "Exclusividade",
      "check.nonexclusive": "Sem exclusividade", "check.free": "Livre de ónus", "check.consent_yes": "Autoriza os dados", "check.consent_no": "Não autoriza os dados",
      "check.manual": "Caixa a marcar à mão"},
    en: {"company.name": "Company: company name", "company.nipc": "Company: company number", "company.hq": "Company: head office", "company.address": "Company: shop address",
      "company.capital": "Company: share capital", "company.registry": "Company: commercial registry", "company.ami": "Company: AMI licence", "company.insurer": "Insurer",
      "company.policy": "Policy number", "company.insured_amount": "Insured amount", "company.ral": "Dispute resolution entity", "company.ral_site": "Dispute entity website",
      "company.manager": "Manager / signs for the agency", "company.agent": "Agent", "company.phone": "Company: phone", "company.email": "Company: email",
      "owner.name": "Client: name", "owner.tax": "Client: tax number", "owner.address": "Client: address", "owner.marital": "Client: marital status", "owner.regime": "Client: property regime",
      "owner.spouse": "Client: spouse", "owner.id_number": "Client: ID document number", "owner.id_valid": "Client: ID valid until", "owner.nationality": "Client: nationality",
      "owner.profession": "Client: profession", "owner.phone": "Client: phone", "owner.email": "Client: email",
      "buyer.name": "Buyer / tenant: name", "buyer.tax": "Buyer / tenant: tax number", "buyer.address": "Buyer / tenant: address", "buyer.marital": "Buyer / tenant: marital status",
      "buyer.regime": "Buyer / tenant: property regime", "buyer.spouse": "Buyer / tenant: spouse", "buyer.id_number": "Buyer / tenant: ID document", "buyer.id_valid": "Buyer / tenant: ID valid until",
      "buyer.nationality": "Buyer / tenant: nationality", "buyer.profession": "Buyer / tenant: profession", "buyer.phone": "Buyer / tenant: phone", "buyer.email": "Buyer / tenant: email",
      "property.address": "Property: address", "property.place": "Property: town", "property.parish": "Property: parish", "property.municipality": "Property: municipality",
      "property.registry_office": "Property: land registry office", "property.descricao": "Property: registry number", "property.artigo": "Property: matrix article",
      "property.license": "Property: use licence", "property.typology": "Property: typology", "property.area": "Property: area", "property.type": "Property: type",
      "deal.price": "Price", "deal.price_words": "Price in words", "deal.commission": "Fee", "deal.vat": "VAT (%)", "deal.duration": "Contract term",
      "process.ref": "Process reference", "contract.number": "Contract number", "contract.date": "Date", "contract.place": "Place", "manual": "Fill in by hand",
      "check.sale": "Tick for a sale", "check.rent": "Tick for a rental", "check.trespasse": "Tick for a business transfer", "check.exclusive": "Exclusive",
      "check.nonexclusive": "Not exclusive", "check.free": "Free of charges", "check.consent_yes": "Consents to data", "check.consent_no": "Does not consent to data",
      "check.manual": "Box ticked by hand"}
  };
  SRC.fr = SRC.en; SRC.es = SRC.en;
  const L4 = {
    pt: {tab_contracts: "Contratos", tp_title: "Contratos e formulários", tp_help: "Carregue os seus modelos em Word (.docx). O programa encontra cada espaço em branco (____, ......, [nome]) e cada caixa ☐, e diz o que vai em cada um. Confirme uma vez; depois cada processo preenche-o sozinho.",
      tp_fields: "campos", tp_numbered: "numerado", tp_to_check: "por confirmar", tp_check: "Ver campos", tp_none: "Ainda não há modelos.", tp_upload: "Carregar modelo Word",
      tp_register: "Registo de contratos (Excel)", tp_cmi_help: "O contrato de mediação imobiliária: use o modelo oficial do IMPIC (Portaria 228/2018) descarregado do sítio do IMPIC, ou o seu modelo aprovado. Carregue-o aqui como qualquer outro.",
      tp_name: "Nome do modelo", tp_filed_as: "Arquivado no processo como", tp_read: "Ler o modelo", tp_read_n: "{n} campos encontrados. Confirme o que é cada um.",
      tp_check_h: "Campos do modelo", tp_check_help: "À direita, o modelo com cada campo marcado; à esquerda, o que o programa acha que vai em cada um. Clique num campo do documento para o encontrar na lista. Mude o que estiver errado; os marcados a vermelho ficam para preencher à mão em cada contrato.",
      tp_numbered_long: "Numerar os contratos (n.º 001/2026...) e pôr no registo", tp_start: "Início", tp_what: "O que é? (ex.: data de entrega das chaves)", tp_del_q: "Apagar este modelo? Os contratos já feitos ficam arquivados.",
      ct_new: "Fazer um documento", ct_fill: "Preencher", ct_made: "Feitos neste processo", ct_none_made: "Ainda nenhum.", ct_no_templates: "Ainda não há modelos. Carregue-os em Definições > Contratos e formulários.",
      ct_tab_help: "O documento é preenchido com os dados do processo, da empresa e das pessoas. O que faltar escreve-se no formulário, e o Word gerado fica arquivado neste processo.",
      ct_missing: "{n} campo(s) por preencher", ct_complete: "Tudo preenchido", ct_generate: "Gerar Word", ct_help: "Os campos a vermelho estão vazios; também se podem deixar em branco e escrever à mão no papel. Clique numa parte do documento para ir ao campo.",
      ct_done: "Documento gerado e arquivado", err_template_docx: "Escolha um ficheiro Word (.docx).", err_template_read: "Não foi possível ler este Word.",
      co_title: "A sua empresa", co_first_help: "Estes dados entram uma vez e o programa usa-os em todos os contratos, formulários e referências. Pode completar depois em Definições.",
      co_help: "Usados em todos os contratos e formulários a partir de agora. Os contratos já feitos não mudam.", co_h_id: "Identificação", co_h_people: "Quem assina", co_h_ins: "Seguro e litígios",
      co_h_ref: "Referências dos processos", co_name: "Firma (nome legal)", co_nipc: "NIPC", co_hq: "Sede", co_address: "Morada da loja", co_city: "Localidade (para \"Feito em...\")",
      co_capital: "Capital social (€)", co_registry: "Conservatória do registo comercial e n.º", co_ami: "Licença AMI n.º", co_phone: "Telefone", co_email: "E-mail",
      co_manager: "Gerente", co_manager_id: "Gerente: documento de identificação", co_manager_nif: "Gerente: NIF", co_agent: "Angariador (se houver)",
      co_insurer: "Seguradora", co_policy: "Apólice n.º", co_insured: "Montante do seguro (€)", co_ral: "Entidade de resolução alternativa de litígios (se aderiu)", co_ral_site: "Sítio da entidade",
      co_ref_prefix: "Letras da referência", co_ref_help: "Cada processo novo recebe a próxima referência, por exemplo {x}. A contagem recomeça cada ano.",
      co_later: "Completar mais tarde", co_ref_now: "Próxima referência", co_missing: "Faltam para os contratos",
      pe_marital: "Estado civil", pe_regime: "Regime de bens", pe_spouse: "Cônjuge", pe_id_number: "Cartão de cidadão / documento n.º", pe_id_valid: "Válido até",
      pe_nationality: "Nacionalidade", pe_profession: "Profissão", pe_birth: "Data de nascimento",
      marital_opts: ["solteiro(a)", "casado(a)", "divorciado(a)", "viúvo(a)", "unido(a) de facto"],
      regime_opts: ["comunhão de adquiridos", "comunhão geral de bens", "separação de bens"], h_contract: "Contrato gerado"},
    en: {tab_contracts: "Contracts", tp_title: "Contracts and forms", tp_help: "Upload your templates in Word (.docx). The program finds every blank (____, ......, [name]) and every box ☐, and says what goes in each one. Confirm once; then every process fills it by itself.",
      tp_fields: "fields", tp_numbered: "numbered", tp_to_check: "to confirm", tp_check: "See fields", tp_none: "No templates yet.", tp_upload: "Upload a Word template",
      tp_register: "Register of contracts (Excel)", tp_cmi_help: "The mediation contract: use IMPIC's official model (Portaria 228/2018) downloaded from IMPIC's website, or your approved model. Upload it here like any other.",
      tp_name: "Template name", tp_filed_as: "Filed in the process as", tp_read: "Read the template", tp_read_n: "{n} fields found. Confirm what each one is.",
      tp_check_h: "Fields of the template", tp_check_help: "On the right, the template with every field marked; on the left, what the program thinks goes in each one. Click a field in the document to find it in the list. Change what is wrong; those in red are filled in by hand in each contract.",
      tp_numbered_long: "Number the contracts (no. 001/2026...) and put them in the register", tp_start: "Start", tp_what: "What is it? (e.g. key handover date)", tp_del_q: "Delete this template? Contracts already made stay filed.",
      ct_new: "Make a document", ct_fill: "Fill in", ct_made: "Made in this process", ct_none_made: "None yet.", ct_no_templates: "No templates yet. Upload them in Settings > Contracts and forms.",
      ct_tab_help: "The document is filled with the data of the process, the company and the people. What is missing is typed in the form, and the Word file made is filed in this process.",
      ct_missing: "{n} field(s) empty", ct_complete: "Everything filled", ct_generate: "Make the Word file", ct_help: "Fields in red are empty; they can also be left blank and written by hand on paper. Click a part of the document to go to its field.",
      ct_done: "Document made and filed", err_template_docx: "Choose a Word file (.docx).", err_template_read: "This Word file could not be read.",
      co_title: "Your company", co_first_help: "Entered once, used by the program in every contract, form and reference. You can complete it later in Settings.",
      co_help: "Used in every contract and form from now on. Contracts already made do not change.", co_h_id: "Identification", co_h_people: "Who signs", co_h_ins: "Insurance and disputes",
      co_h_ref: "Process references", co_name: "Legal name", co_nipc: "Company number (NIPC)", co_hq: "Head office", co_address: "Shop address", co_city: "Town (for the signing place)",
      co_capital: "Share capital (€)", co_registry: "Commercial registry office and number", co_ami: "AMI licence no.", co_phone: "Phone", co_email: "Email",
      co_manager: "Manager", co_manager_id: "Manager: ID document", co_manager_nif: "Manager: tax number", co_agent: "Agent (if any)",
      co_insurer: "Insurer", co_policy: "Policy no.", co_insured: "Insured amount (€)", co_ral: "Alternative dispute resolution entity (if a member)", co_ral_site: "Entity website",
      co_ref_prefix: "Reference letters", co_ref_help: "Every new process gets the next reference, for example {x}. The count starts again every year.",
      co_later: "Complete later", co_ref_now: "Next reference", co_missing: "Missing for the contracts",
      pe_marital: "Marital status", pe_regime: "Property regime", pe_spouse: "Spouse", pe_id_number: "ID document no.", pe_id_valid: "Valid until",
      pe_nationality: "Nationality", pe_profession: "Profession", pe_birth: "Date of birth",
      marital_opts: ["solteiro(a)", "casado(a)", "divorciado(a)", "viúvo(a)", "unido(a) de facto"],
      regime_opts: ["comunhão de adquiridos", "comunhão geral de bens", "separação de bens"], h_contract: "Contract made"}
  };
  L4.fr = Object.assign({}, L4.en, {tab_contracts: "Contrats", tp_title: "Contrats et formulaires", co_title: "Votre entreprise", ct_generate: "Créer le fichier Word", ct_fill: "Remplir", tp_upload: "Charger un modèle Word"});
  L4.es = Object.assign({}, L4.en, {tab_contracts: "Contratos", tp_title: "Contratos y formularios", co_title: "Su empresa", ct_generate: "Generar Word", ct_fill: "Rellenar", tp_upload: "Subir plantilla Word"});
  for (const l of ["pt", "en", "fr", "es"]) Object.assign(T[l], L4[l], {src_names: SRC[l]});
})();
/* V3.2: kinds of process and references, listings, people in contracts, commission invoices, photos and videos */
Object.assign(T.pt, {biz_sale: "Venda", biz_buy: "Compra", biz_rent: "Arrendamento", biz_transfer: "Trespasse", prop_client_buyer: "Cliente (comprador)",
  biz_card: "Tipos de processo e referências", biz_help: "Cada tipo tem a sua contagem, que recomeça todos os anos: {x}. Mudar uma palavra só vale para os processos novos; as referências já dadas nunca mudam.",
  biz_kind: "Tipo", biz_code: "Palavra na referência", biz_next: "Próxima", biz_add: "Novo tipo de processo", biz_name: "Nome", biz_base: "Segue as etapas de",
  biz_add_help: "Um tipo novo (Permuta, Terreno...) tem a sua própria referência e segue as etapas e os documentos de um tipo que já existe.",
  biz_add_btn: "Juntar o tipo", biz_name_needed: "Escreva o nome do tipo.", biz_in_use: "Há processos deste tipo; não pode ser apagado.", biz_follows: "segue",
  ct_owner: "Proprietário", ct_buyer: "Comprador", ct_seller: "Vendedor", ct_client_buyer: "Cliente (comprador)", ct_landlord: "Senhorio", ct_tenant: "Inquilino",
  ct_transferor: "Trespassante", ct_transferee: "Trespassário", ct_nobody: "Ninguém ligado ao processo", ct_pick: "Escolher",
  make_doc: "Fazer documento", md_model: "Modelo", md_process: "Processo", md_no_models: "Ainda não há modelos. Carregue-os em Definições.", board_none: "Nenhum processo encontrado.",
  listings: "Anúncios", lst_add: "Juntar anúncio", lst_none: "Nenhum anúncio.", lst_portal: "Portal", lst_code: "Código do anúncio no portal", lst_url: "Link do anúncio",
  lst_date: "Publicado em", lst_open: "Abrir", lst_removed: "retirado", lst_mark_removed: "Marcar como retirado", lst_mark_active: "Marcar como ativo",
  lst_help: "O código é o número que o portal dá ao anúncio, e o que quem telefona costuma dizer. Procurar esse número na lista de processos abre este processo. Se ficar vazio, é tirado do link.",
  err_listing_empty: "Indique o portal, o código ou o link.", err_url: "Link inválido.",
  set_ia_auto_income: "Enviar também as faturas da comissão (entram como receita)", inc_send_ia: "Enviar para o Invoice Archive", inc_sent: "Enviada para {p}",
  media_tab: "Fotos e vídeos", media_photos_n: "fotos", media_videos_n: "vídeos", media_add: "Juntar fotos e vídeos", no_media: "Ainda não há fotos nem vídeos.",
  media_help: "As fotos ficam em Fotografias e os vídeos em Vídeos, dentro da pasta do processo. Os originais no cartão ou no disco não são mexidos.",
  media_own: "Próprias", media_hired: "Fotógrafo contratado", media_earlier: "Juntas antes", media_author: "Quem fez", media_author_ph: "Nome do fotógrafo ou da empresa",
  media_note_ph: "Ex.: sessão de 12/12, drone", media_rights_help: "Quem fez fica registado: créditos e direitos de uso das imagens. Um fotógrafo pago pode ser ligado à despesa.",
  media_copy: "Copiar para o processo", media_copy_anyway: "Copiar mesmo assim", media_big_warn: "São {s}: mais de {g} GB vão para a pasta do arquivo e para a cópia de segurança. Confirme que o disco tem espaço.",
  media_too_big_drop: "Muito grande para largar: {f}. Use o botão Juntar fotos e vídeos, que copia diretamente do disco.",
  media_sending: "A receber os ficheiros...", media_copying: "A copiar {a} de {b}:", media_done: "{n} ficheiro(s) juntos", media_dups: "{n} já estavam no arquivo",
  media_batch: "Fotos e vídeos: quem fez", media_expense: "Despesa ligada (fotógrafo pago)", media_need_proc: "Os vídeos entram pelo processo: abra o processo e largue-os em Fotos e vídeos.",
  video_open_hint: "Se o vídeo não tocar aqui, use Abrir no programa.", err_media_type: "Esse ficheiro não é uma foto nem um vídeo.", err_media_busy: "Ainda está a copiar outros ficheiros. Espere que acabe.",
  h_listing_added: "Anúncio juntado", h_listing_edited: "Anúncio alterado", h_listing_removed: "Anúncio apagado", h_doc_sent_ia: "Enviado para o Invoice Archive"});
Object.assign(T.en, {biz_sale: "Sale", biz_buy: "Purchase", biz_rent: "Rental", biz_transfer: "Business transfer", prop_client_buyer: "Client (buyer)",
  biz_card: "Kinds of process and references", biz_help: "Each kind has its own count, which starts again every year: {x}. A new word only applies to new processes; references already given never change.",
  biz_kind: "Kind", biz_code: "Word in the reference", biz_next: "Next", biz_add: "New kind of process", biz_name: "Name", biz_base: "Follows the stages of",
  biz_add_help: "A new kind (exchange, land...) has its own reference and follows the stages and documents of an existing kind.",
  biz_add_btn: "Add the kind", biz_name_needed: "Type the name of the kind.", biz_in_use: "Processes of this kind exist; it cannot be deleted.", biz_follows: "follows",
  ct_owner: "Owner", ct_buyer: "Buyer", ct_seller: "Seller", ct_client_buyer: "Client (buyer)", ct_landlord: "Landlord", ct_tenant: "Tenant",
  ct_transferor: "Transferor", ct_transferee: "Transferee", ct_nobody: "Nobody linked to the process", ct_pick: "Choose",
  make_doc: "Make a document", md_model: "Template", md_process: "Process", md_no_models: "No templates yet. Upload them in Settings.", board_none: "No process found.",
  listings: "Listings", lst_add: "Add listing", lst_none: "No listing.", lst_portal: "Portal", lst_code: "Ad code on the portal", lst_url: "Link to the ad",
  lst_date: "Published on", lst_open: "Open", lst_removed: "removed", lst_mark_removed: "Mark as removed", lst_mark_active: "Mark as active",
  lst_help: "The code is the number the portal gives the ad, and what callers usually quote. Searching for it in the process list opens this process. Left empty, it is taken from the link.",
  err_listing_empty: "Give the portal, the code or the link.", err_url: "Invalid link.",
  set_ia_auto_income: "Also send the commission invoices (filed as income)", inc_send_ia: "Send to Invoice Archive", inc_sent: "Sent to {p}",
  media_tab: "Photos and videos", media_photos_n: "photos", media_videos_n: "videos", media_add: "Add photos and videos", no_media: "No photos or videos yet.",
  media_help: "Photos go to Photos and videos to Videos, inside the process folder. The originals on the card or disk are not touched.",
  media_own: "Own", media_hired: "Hired photographer", media_earlier: "Added earlier", media_author: "Made by", media_author_ph: "Photographer or company name",
  media_note_ph: "E.g. shoot of 12/12, drone", media_rights_help: "Who made them is recorded: credits and the right to use the images. A paid photographer can be linked to the expense.",
  media_copy: "Copy into the process", media_copy_anyway: "Copy anyway", media_big_warn: "That is {s}: more than {g} GB goes into the archive folder and into the backup. Check the disk has room.",
  media_too_big_drop: "Too large to drop: {f}. Use Add photos and videos, which copies straight from the disk.",
  media_sending: "Receiving the files...", media_copying: "Copying {a} of {b}:", media_done: "{n} file(s) added", media_dups: "{n} were already in the archive",
  media_batch: "Photos and videos: made by", media_expense: "Linked expense (paid photographer)", media_need_proc: "Videos go into a process: open the process and drop them in Photos and videos.",
  video_open_hint: "If the video does not play here, use Open in its program.", err_media_type: "That file is not a photo or a video.", err_media_busy: "Other files are still being copied. Wait until it finishes.",
  h_listing_added: "Listing added", h_listing_edited: "Listing changed", h_listing_removed: "Listing deleted", h_doc_sent_ia: "Sent to Invoice Archive"});
Object.assign(T.fr, {biz_sale: "Vente", biz_buy: "Achat", biz_rent: "Location", biz_transfer: "Cession de fonds", prop_client_buyer: "Client (acheteur)",
  biz_card: "Types de dossier et références", biz_help: "Chaque type a son propre compteur, qui recommence chaque année : {x}. Un nouveau mot ne vaut que pour les nouveaux dossiers ; les références déjà données ne changent jamais.",
  biz_kind: "Type", biz_code: "Mot dans la référence", biz_next: "Prochaine", biz_add: "Nouveau type de dossier", biz_name: "Nom", biz_base: "Suit les étapes de",
  biz_add_help: "Un nouveau type (échange, terrain...) a sa propre référence et suit les étapes et les documents d'un type existant.",
  biz_add_btn: "Ajouter le type", biz_name_needed: "Écrivez le nom du type.", biz_in_use: "Des dossiers de ce type existent ; il ne peut pas être supprimé.", biz_follows: "suit",
  ct_owner: "Propriétaire", ct_buyer: "Acheteur", ct_seller: "Vendeur", ct_client_buyer: "Client (acheteur)", ct_landlord: "Bailleur", ct_tenant: "Locataire",
  ct_transferor: "Cédant", ct_transferee: "Cessionnaire", ct_nobody: "Personne n'est lié au dossier", ct_pick: "Choisir",
  make_doc: "Créer un document", md_model: "Modèle", md_process: "Dossier", md_no_models: "Aucun modèle. Chargez-les dans Paramètres.", board_none: "Aucun dossier trouvé.",
  listings: "Annonces", lst_add: "Ajouter une annonce", lst_none: "Aucune annonce.", lst_portal: "Portail", lst_code: "Code de l'annonce sur le portail", lst_url: "Lien de l'annonce",
  lst_date: "Publiée le", lst_open: "Ouvrir", lst_removed: "retirée", lst_mark_removed: "Marquer comme retirée", lst_mark_active: "Marquer comme active",
  lst_help: "Le code est le numéro que le portail donne à l'annonce, celui que cite la personne qui appelle. Le chercher dans la liste des dossiers ouvre ce dossier. Vide, il est pris dans le lien.",
  err_listing_empty: "Indiquez le portail, le code ou le lien.", err_url: "Lien invalide.",
  set_ia_auto_income: "Envoyer aussi les factures de commission (classées en recettes)", inc_send_ia: "Envoyer à Invoice Archive", inc_sent: "Envoyée dans {p}",
  media_tab: "Photos et vidéos", media_photos_n: "photos", media_videos_n: "vidéos", media_add: "Ajouter photos et vidéos", no_media: "Pas encore de photos ni de vidéos.",
  media_help: "Les photos vont dans Photos et les vidéos dans Vidéos, dans le dossier. Les originaux sur la carte ou le disque ne sont pas touchés.",
  media_own: "Les nôtres", media_hired: "Photographe engagé", media_earlier: "Ajoutées avant", media_author: "Réalisées par", media_author_ph: "Nom du photographe ou de la société",
  media_note_ph: "Ex. : séance du 12/12, drone", media_rights_help: "L'auteur est noté : crédits et droits d'utilisation des images. Un photographe payé peut être lié à la dépense.",
  media_copy: "Copier dans le dossier", media_copy_anyway: "Copier quand même", media_big_warn: "Cela fait {s} : plus de {g} Go vont dans le dossier d'archives et dans la sauvegarde. Vérifiez la place sur le disque.",
  media_too_big_drop: "Trop grand pour être déposé : {f}. Utilisez Ajouter photos et vidéos, qui copie directement depuis le disque.",
  media_sending: "Réception des fichiers...", media_copying: "Copie {a} sur {b} :", media_done: "{n} fichier(s) ajouté(s)", media_dups: "{n} étaient déjà dans les archives",
  media_batch: "Photos et vidéos : auteur", media_expense: "Dépense liée (photographe payé)", media_need_proc: "Les vidéos entrent par un dossier : ouvrez-le et déposez-les dans Photos et vidéos.",
  video_open_hint: "Si la vidéo ne se lit pas ici, utilisez Ouvrir dans son programme.", err_media_type: "Ce fichier n'est ni une photo ni une vidéo.", err_media_busy: "D'autres fichiers sont encore en copie. Attendez la fin.",
  h_listing_added: "Annonce ajoutée", h_listing_edited: "Annonce modifiée", h_listing_removed: "Annonce supprimée", h_doc_sent_ia: "Envoyé à Invoice Archive"});
Object.assign(T.es, {biz_sale: "Venta", biz_buy: "Compra", biz_rent: "Alquiler", biz_transfer: "Traspaso", prop_client_buyer: "Cliente (comprador)",
  biz_card: "Tipos de proceso y referencias", biz_help: "Cada tipo tiene su propia cuenta, que empieza de nuevo cada año: {x}. Una palabra nueva solo vale para los procesos nuevos; las referencias ya dadas no cambian nunca.",
  biz_kind: "Tipo", biz_code: "Palabra en la referencia", biz_next: "Siguiente", biz_add: "Nuevo tipo de proceso", biz_name: "Nombre", biz_base: "Sigue las etapas de",
  biz_add_help: "Un tipo nuevo (permuta, terreno...) tiene su propia referencia y sigue las etapas y los documentos de un tipo que ya existe.",
  biz_add_btn: "Añadir el tipo", biz_name_needed: "Escriba el nombre del tipo.", biz_in_use: "Hay procesos de este tipo; no se puede borrar.", biz_follows: "sigue",
  ct_owner: "Propietario", ct_buyer: "Comprador", ct_seller: "Vendedor", ct_client_buyer: "Cliente (comprador)", ct_landlord: "Arrendador", ct_tenant: "Inquilino",
  ct_transferor: "Cedente", ct_transferee: "Cesionario", ct_nobody: "Nadie vinculado al proceso", ct_pick: "Elegir",
  make_doc: "Hacer documento", md_model: "Plantilla", md_process: "Proceso", md_no_models: "Aún no hay plantillas. Súbalas en Ajustes.", board_none: "Ningún proceso encontrado.",
  listings: "Anuncios", lst_add: "Añadir anuncio", lst_none: "Ningún anuncio.", lst_portal: "Portal", lst_code: "Código del anuncio en el portal", lst_url: "Enlace del anuncio",
  lst_date: "Publicado el", lst_open: "Abrir", lst_removed: "retirado", lst_mark_removed: "Marcar como retirado", lst_mark_active: "Marcar como activo",
  lst_help: "El código es el número que el portal da al anuncio, el que suele decir quien llama. Buscarlo en la lista de procesos abre este proceso. Si queda vacío, se toma del enlace.",
  err_listing_empty: "Indique el portal, el código o el enlace.", err_url: "Enlace no válido.",
  set_ia_auto_income: "Enviar también las facturas de comisión (como ingreso)", inc_send_ia: "Enviar a Invoice Archive", inc_sent: "Enviada a {p}",
  media_tab: "Fotos y vídeos", media_photos_n: "fotos", media_videos_n: "vídeos", media_add: "Añadir fotos y vídeos", no_media: "Aún no hay fotos ni vídeos.",
  media_help: "Las fotos van a Fotos y los vídeos a Vídeos, dentro de la carpeta del proceso. Los originales en la tarjeta o el disco no se tocan.",
  media_own: "Propias", media_hired: "Fotógrafo contratado", media_earlier: "Añadidas antes", media_author: "Hechas por", media_author_ph: "Nombre del fotógrafo o de la empresa",
  media_note_ph: "Ej.: sesión del 12/12, dron", media_rights_help: "Queda registrado quién las hizo: créditos y derechos de uso. Un fotógrafo pagado puede vincularse al gasto.",
  media_copy: "Copiar al proceso", media_copy_anyway: "Copiar de todos modos", media_big_warn: "Son {s}: más de {g} GB van a la carpeta del archivo y a la copia de seguridad. Compruebe que hay espacio en el disco.",
  media_too_big_drop: "Demasiado grande para soltar: {f}. Use Añadir fotos y vídeos, que copia directamente del disco.",
  media_sending: "Recibiendo los archivos...", media_copying: "Copiando {a} de {b}:", media_done: "{n} archivo(s) añadidos", media_dups: "{n} ya estaban en el archivo",
  media_batch: "Fotos y vídeos: quién las hizo", media_expense: "Gasto vinculado (fotógrafo pagado)", media_need_proc: "Los vídeos entran por un proceso: ábralo y suéltelos en Fotos y vídeos.",
  video_open_hint: "Si el vídeo no se reproduce aquí, use Abrir en su programa.", err_media_type: "Ese archivo no es una foto ni un vídeo.", err_media_busy: "Todavía se están copiando otros archivos. Espere a que termine.",
  h_listing_added: "Anuncio añadido", h_listing_edited: "Anuncio cambiado", h_listing_removed: "Anuncio borrado", h_doc_sent_ia: "Enviado a Invoice Archive"});
Object.assign(T.pt, {promise_date: "Data do contrato-promessa", transfer_date: "Data do trespasse", reserve_date: "Data da reserva", lease_date: "Data do contrato"});
Object.assign(T.en, {promise_date: "Promissory contract date", transfer_date: "Transfer date", reserve_date: "Reservation date", lease_date: "Lease date"});
Object.assign(T.fr, {promise_date: "Date de la promesse", transfer_date: "Date de la cession", reserve_date: "Date de réservation", lease_date: "Date du bail"});
Object.assign(T.es, {promise_date: "Fecha de la promesa", transfer_date: "Fecha del traspaso", reserve_date: "Fecha de reserva", lease_date: "Fecha del contrato"});
/* V3.3: templates by kind of process */
Object.assign(T.pt, {tp_biz: "Usado nos processos de", tp_biz_help: "O separador Contratos de um processo só mostra os modelos do seu tipo. Todos marcados: aparece em todos.", tp_biz_all: "todos os tipos",
  ct_hidden: "{n} modelo(s) de outros tipos não aparecem num processo de {b}."});
Object.assign(T.en, {tp_biz: "Used in processes of", tp_biz_help: "A process's Contracts tab only shows the templates of its kind. All ticked: shown everywhere.", tp_biz_all: "every kind",
  ct_hidden: "{n} template(s) for other kinds are not shown in a {b} process."});
Object.assign(T.fr, {tp_biz: "Utilisé dans les dossiers de", tp_biz_help: "L'onglet Contrats d'un dossier ne montre que les modèles de son type. Tout coché : partout.", tp_biz_all: "tous les types",
  ct_hidden: "{n} modèle(s) d'autres types ne sont pas montrés dans un dossier {b}."});
Object.assign(T.es, {tp_biz: "Se usa en procesos de", tp_biz_help: "La pestaña Contratos de un proceso solo muestra las plantillas de su tipo. Todos marcados: aparece en todos.", tp_biz_all: "todos los tipos",
  ct_hidden: "{n} plantilla(s) de otros tipos no aparecen en un proceso de {b}."});
/* V3.3: data for the official mediation contract */
(function () {
  const X = {
    pt: {"company.registry_no": "Empresa: n.º de matrícula", "owner.role_word": "Cliente: na qualidade de (Proprietário, Senhorio...)",
      "property.rooms": "Imóvel: divisões assoalhadas", "deal.commission_pct": "Comissão: percentagem", "deal.commission_amount": "Comissão: valor fixo",
      "deal.commission_words": "Comissão: valor por extenso", "contract.seq": "N.º do contrato", "contract.year": "Ano", "contract.day": "Dia", "contract.month": "Mês",
      "check.comm_pct": "☐ Remuneração em percentagem", "check.comm_fixed": "☐ Remuneração em valor fixo"},
    en: {"company.registry_no": "Company: registry number", "owner.role_word": "Client: capacity (owner, landlord...)",
      "property.rooms": "Property: main rooms", "deal.commission_pct": "Commission: percentage", "deal.commission_amount": "Commission: fixed amount",
      "deal.commission_words": "Commission: amount in words", "contract.seq": "Contract no.", "contract.year": "Year", "contract.day": "Day", "contract.month": "Month",
      "check.comm_pct": "☐ Fee as a percentage", "check.comm_fixed": "☐ Fixed fee"},
  };
  X.fr = Object.assign({}, X.en, {"company.registry_no": "Agence : n.º d'immatriculation", "owner.role_word": "Client : en qualité de",
    "property.rooms": "Bien : pièces principales", "deal.commission_pct": "Commission : pourcentage", "deal.commission_amount": "Commission : montant fixe",
    "deal.commission_words": "Commission : montant en lettres", "contract.seq": "N.º du contrat", "contract.year": "Année", "contract.day": "Jour", "contract.month": "Mois",
    "check.comm_pct": "☐ Rémunération en pourcentage", "check.comm_fixed": "☐ Rémunération fixe"});
  X.es = Object.assign({}, X.en, {"company.registry_no": "Agencia: n.º de matrícula", "owner.role_word": "Cliente: en calidad de",
    "property.rooms": "Inmueble: habitaciones", "deal.commission_pct": "Comisión: porcentaje", "deal.commission_amount": "Comisión: importe fijo",
    "deal.commission_words": "Comisión: importe en letras", "contract.seq": "N.º del contrato", "contract.year": "Año", "contract.day": "Día", "contract.month": "Mes",
    "check.comm_pct": "☐ Remuneración en porcentaje", "check.comm_fixed": "☐ Remuneración fija"});
  for (const l of ["pt", "en", "fr", "es"]) T[l].src_names = Object.assign({}, T[l].src_names, X[l]);
})();
Object.assign(T.pt, {co_registry: "Conservatória do Registo Comercial", co_registry_no: "N.º de matrícula (vazio: o NIPC)"});
Object.assign(T.en, {co_registry: "Commercial registry office", co_registry_no: "Registry number (empty: the NIPC)"});
Object.assign(T.fr, {co_registry: "Registre du commerce (bureau)", co_registry_no: "N.º d'immatriculation (vide : le NIPC)"});
Object.assign(T.es, {co_registry: "Registro mercantil (oficina)", co_registry_no: "N.º de matrícula (vacío: el NIPC)"});
(function () {
  const X = {pt: {"deal.vat_pct": "IVA % (remuneração em percentagem)", "deal.vat_fixed": "IVA % (remuneração em valor fixo)"},
    en: {"deal.vat_pct": "VAT % (percentage fee)", "deal.vat_fixed": "VAT % (fixed fee)"},
    fr: {"deal.vat_pct": "TVA % (rémunération en pourcentage)", "deal.vat_fixed": "TVA % (rémunération fixe)"},
    es: {"deal.vat_pct": "IVA % (remuneración en porcentaje)", "deal.vat_fixed": "IVA % (remuneración fija)"}};
  for (const l of ["pt", "en", "fr", "es"]) T[l].src_names = Object.assign({}, T[l].src_names, X[l]);
})();
/* V3.4: contracts tab, contracts without a process, logo and header, bold data */
Object.assign(T.pt, {contracts: "Contratos", ct_no_process: "Sem processo", ct_no_process_help: "fica em Contratos e pode ser ligado a um processo depois",
  ct_link: "Ligar a um processo", ct_link_help: "O contrato passa para a pasta do processo e aparece no separador Contratos dele, com o mesmo número.", ct_linked: "Contrato ligado ao processo.",
  cp_search: "Procurar n.º, modelo, pessoa, processo", cp_all: "Todos", cp_no: "N.º", cp_parties: "Pessoas", cp_none: "Ainda não há contratos. Use + Fazer documento.", cp_none_match: "Nenhum contrato encontrado.",
  cp_help: "Um contrato feito sem processo fica em Contratos/ano, numerado. Pode ser ligado a um processo quando ele existir.",
  logo_none: "Sem logótipo", logo_add: "Juntar logótipo", logo_change: "Mudar logótipo", logo_remove: "Retirar logótipo",
  logo_help: "Aparece à esquerda no cabeçalho dos documentos, sempre com a mesma altura (1,6 cm); as margens vazias à volta são cortadas. Morada e contactos ficam à direita.",
  co_website: "Site", tp_bold: "Dados preenchidos a negrito", tp_header: "Usar o cabeçalho da empresa (logótipo, morada, contactos)",
  tp_header_help: "Desligue se o modelo já tem o seu próprio cabeçalho ou se imprime em papel timbrado.", tp_header_nologo: "Ainda não há logótipo: o cabeçalho leva o nome da empresa. Junte o logótipo em Definições > A sua empresa.",
  cmi_restore: "Repor o modelo oficial (CMI)", cmi_restored: "Modelo oficial reposto.", cmi_failed: "Não foi possível criar o modelo oficial.",
  tp_cmi_help: "O contrato de mediação oficial (Portaria 228/2018) já vem incluído. Antes do primeiro uso, a mediadora envia uma cópia preenchida com os seus dados ao IMPIC (cmi@impic.pt), pelo menos 5 dias úteis antes.",
  err_contract_linked: "Este contrato já pertence a um processo.", err_logo: "Não foi possível ler essa imagem.", err_file_missing: "O ficheiro não foi encontrado."});
Object.assign(T.en, {contracts: "Contracts", ct_no_process: "No process", ct_no_process_help: "kept in Contracts, can be linked to a process later",
  ct_link: "Link to a process", ct_link_help: "The contract moves into the process folder and shows in its Contracts tab, with the same number.", ct_linked: "Contract linked to the process.",
  cp_search: "Search no., template, person, process", cp_all: "All", cp_no: "No.", cp_parties: "People", cp_none: "No contracts yet. Use + Make a document.", cp_none_match: "No contract found.",
  cp_help: "A contract made without a process is kept in Contracts/year, numbered. It can be linked to a process once there is one.",
  logo_none: "No logo", logo_add: "Add logo", logo_change: "Change logo", logo_remove: "Remove logo",
  logo_help: "Shown on the left of the document header, always the same height (1.6 cm); empty margins around it are cut. Address and contacts go on the right.",
  co_website: "Website", tp_bold: "Filled data in bold", tp_header: "Use the company header (logo, address, contacts)",
  tp_header_help: "Turn off if the template has its own header or you print on letterhead.", tp_header_nologo: "No logo yet: the header shows the company name. Add the logo in Settings > Your company.",
  cmi_restore: "Restore the official template (CMI)", cmi_restored: "Official template restored.", cmi_failed: "Could not create the official template.",
  tp_cmi_help: "The official mediation contract (Portaria 228/2018) is included. Before first use, the agency sends a copy filled with its data to IMPIC (cmi@impic.pt), at least 5 working days before.",
  err_contract_linked: "This contract already belongs to a process.", err_logo: "Could not read that picture.", err_file_missing: "The file was not found."});
Object.assign(T.fr, {contracts: "Contrats", ct_no_process: "Sans dossier", ct_no_process_help: "gardé dans Contrats, peut être lié à un dossier plus tard",
  ct_link: "Lier à un dossier", ct_link_help: "Le contrat passe dans le dossier et apparaît dans son onglet Contrats, avec le même numéro.", ct_linked: "Contrat lié au dossier.",
  cp_search: "Chercher n.º, modèle, personne, dossier", cp_all: "Tous", cp_no: "N.º", cp_parties: "Personnes", cp_none: "Pas encore de contrats. Utilisez + Créer un document.", cp_none_match: "Aucun contrat trouvé.",
  cp_help: "Un contrat fait sans dossier est gardé dans Contrats/année, numéroté. Il peut être lié à un dossier quand il existe.",
  logo_none: "Pas de logo", logo_add: "Ajouter le logo", logo_change: "Changer le logo", logo_remove: "Retirer le logo",
  logo_help: "À gauche de l'en-tête des documents, toujours à la même hauteur (1,6 cm) ; les marges vides autour sont coupées. Adresse et contacts à droite.",
  co_website: "Site", tp_bold: "Données remplies en gras", tp_header: "Utiliser l'en-tête de la société (logo, adresse, contacts)",
  tp_header_help: "Désactivez si le modèle a son propre en-tête ou si vous imprimez sur papier à en-tête.", tp_header_nologo: "Pas encore de logo : l'en-tête montre le nom de la société. Ajoutez le logo dans Paramètres.",
  cmi_restore: "Rétablir le modèle officiel (CMI)", cmi_restored: "Modèle officiel rétabli.", cmi_failed: "Impossible de créer le modèle officiel.",
  tp_cmi_help: "Le contrat de médiation officiel (Portaria 228/2018) est inclus. Avant la première utilisation, l'agence envoie une copie remplie à l'IMPIC (cmi@impic.pt), au moins 5 jours ouvrables avant.",
  err_contract_linked: "Ce contrat appartient déjà à un dossier.", err_logo: "Impossible de lire cette image.", err_file_missing: "Fichier introuvable."});
Object.assign(T.es, {contracts: "Contratos", ct_no_process: "Sin proceso", ct_no_process_help: "queda en Contratos y puede vincularse a un proceso después",
  ct_link: "Vincular a un proceso", ct_link_help: "El contrato pasa a la carpeta del proceso y aparece en su pestaña Contratos, con el mismo número.", ct_linked: "Contrato vinculado al proceso.",
  cp_search: "Buscar n.º, plantilla, persona, proceso", cp_all: "Todos", cp_no: "N.º", cp_parties: "Personas", cp_none: "Aún no hay contratos. Use + Hacer documento.", cp_none_match: "Ningún contrato encontrado.",
  cp_help: "Un contrato hecho sin proceso queda en Contratos/año, numerado. Puede vincularse a un proceso cuando exista.",
  logo_none: "Sin logotipo", logo_add: "Añadir logotipo", logo_change: "Cambiar logotipo", logo_remove: "Quitar logotipo",
  logo_help: "A la izquierda de la cabecera de los documentos, siempre con la misma altura (1,6 cm); los márgenes vacíos se recortan. Dirección y contactos a la derecha.",
  co_website: "Web", tp_bold: "Datos rellenados en negrita", tp_header: "Usar la cabecera de la empresa (logotipo, dirección, contactos)",
  tp_header_help: "Desactívelo si la plantilla ya tiene cabecera o si imprime en papel con membrete.", tp_header_nologo: "Aún no hay logotipo: la cabecera muestra el nombre de la empresa. Añádalo en Ajustes.",
  cmi_restore: "Restablecer el modelo oficial (CMI)", cmi_restored: "Modelo oficial restablecido.", cmi_failed: "No se pudo crear el modelo oficial.",
  tp_cmi_help: "El contrato de mediación oficial (Portaria 228/2018) ya está incluido. Antes del primer uso, la agencia envía una copia rellenada al IMPIC (cmi@impic.pt), al menos 5 días hábiles antes.",
  err_contract_linked: "Este contrato ya pertenece a un proceso.", err_logo: "No se pudo leer esa imagen.", err_file_missing: "No se encontró el archivo."});
Object.assign(T.pt, {view: "Ver"}); Object.assign(T.en, {view: "View"}); Object.assign(T.fr, {view: "Voir"}); Object.assign(T.es, {view: "Ver"});
Object.assign(T.pt, {tp_keep: "Manter as cláusulas inteiras (não cortar no fim da página)"});
Object.assign(T.en, {tp_keep: "Keep clauses whole (no cut at the end of a page)"});
Object.assign(T.fr, {tp_keep: "Garder les clauses entières (pas de coupure en bas de page)"});
Object.assign(T.es, {tp_keep: "Mantener las cláusulas enteras (sin cortes al final de la página)"});
Object.assign(T.pt, {upd_pick_help: "Escolha o ficheiro UPDATE (zip) e clique em Abrir, sem o descompactar. Também pode arrastar o zip para qualquer sítio da janela."});
Object.assign(T.en, {upd_pick_help: "Choose the UPDATE file (zip) and press Open, without unzipping it. You can also drag the zip anywhere onto the window."});
Object.assign(T.fr, {upd_pick_help: "Choisissez le fichier UPDATE (zip) et cliquez sur Ouvrir, sans le décompresser. Vous pouvez aussi glisser le zip n'importe où sur la fenêtre."});
Object.assign(T.es, {upd_pick_help: "Elija el archivo UPDATE (zip) y pulse Abrir, sin descomprimirlo. También puede arrastrar el zip a cualquier parte de la ventana."});
/* V4.0: invoices and reports in the program */
Object.assign(T.pt, {invoices: "Faturas", reports: "Relatórios", inv_add: "Juntar faturas", inv_to_accountant: "Enviar ao contabilista", inv_all_kinds: "Despesas e receitas",
  inv_all_procs: "Todos os processos", inv_no_proc: "Sem processo (fatura geral)", inv_general: "geral", inv_search: "Procurar fornecedor, cliente, NIF, n.º",
  inv_party: "Fornecedor / cliente", inv_number: "N.º da fatura", inv_total: "Total", inv_vat: "IVA", inv_client: "Cliente", inv_kind: "Tipo",
  inv_none: "Nenhuma fatura neste período.", inv_none_proc: "Ainda não há faturas ligadas a este processo.", inv_edit: "Corrigir fatura",
  inv_edit_help: "O ficheiro não muda; se o nome, a data ou o tipo mudarem, as cópias nas pastas são renomeadas.",
  inv_help: "Cada fatura fica em Contabilidade/ano/mês (Despesas ou Receitas) para o contabilista, e na pasta do fornecedor ou cliente. Ligada a um processo, aparece também nesse processo.",
  inv_proc_help: "Uma fatura pode não ter processo: renda do escritório, telefone, combustível do dia a dia.",
  inv_from_qr: "Dados lidos do código QR da fatura (AT).", comm_invoiced: "Comissão faturada",
  ia_import: "Importar do Invoice Archive", ia_import_q: "Copiar as {n} faturas do Invoice Archive para este programa? O Invoice Archive fica como está; as que já existirem aqui são saltadas.",
  ia_importing: "A importar {a} de {b}...", ia_imported: "{n} faturas importadas, {d} já existiam.", ia_errors: "com erro", err_ia_none: "O Invoice Archive não foi encontrado neste computador.",
  rp_year_all: "Ano inteiro", rp_excel: "Exportar Excel", rp_vat: "IVA por trimestre (estimativa)", rp_vat_out: "IVA liquidado", rp_vat_in: "IVA dedutível", rp_vat_due: "IVA a pagar (estimativa)",
  rp_vat_note: "Calculado a partir das faturas arquivadas (código QR ou valor escrito). É uma estimativa para conferir com o contabilista: não substitui a declaração periódica de IVA, que é entregue no Portal das Finanças.",
  rp_procs: "Por processo", rp_cats: "Despesas por categoria", rp_none: "Sem dados neste período.",
  rp_missing: "{a} fatura(s) sem valor e {v} sem IVA indicado: corrija-as em Faturas para os números ficarem completos.", quarter: "Trimestre"});
Object.assign(T.en, {invoices: "Invoices", reports: "Reports", inv_add: "Add invoices", inv_to_accountant: "Send to the accountant", inv_all_kinds: "Expenses and income",
  inv_all_procs: "All processes", inv_no_proc: "No process (general invoice)", inv_general: "general", inv_search: "Search supplier, client, tax no., no.",
  inv_party: "Supplier / client", inv_number: "Invoice no.", inv_total: "Total", inv_vat: "VAT", inv_client: "Client", inv_kind: "Kind",
  inv_none: "No invoices in this period.", inv_none_proc: "No invoices linked to this process yet.", inv_edit: "Correct invoice",
  inv_edit_help: "The file does not change; if the name, date or kind change, the copies in the folders are renamed.",
  inv_help: "Each invoice goes to Accounting/year/month (Expenses or Income) for the accountant, and to the supplier or client folder. Linked to a process, it also shows in that process.",
  inv_proc_help: "An invoice may have no process: office rent, phone, everyday fuel.",
  inv_from_qr: "Data read from the invoice's QR code (AT).", comm_invoiced: "Commission invoiced",
  ia_import: "Import from Invoice Archive", ia_import_q: "Copy the {n} invoices of Invoice Archive into this program? Invoice Archive stays as it is; invoices already here are skipped.",
  ia_importing: "Importing {a} of {b}...", ia_imported: "{n} invoices imported, {d} were already here.", ia_errors: "with an error", err_ia_none: "Invoice Archive was not found on this computer.",
  rp_year_all: "Whole year", rp_excel: "Export Excel", rp_vat: "VAT per quarter (estimate)", rp_vat_out: "VAT charged", rp_vat_in: "VAT deductible", rp_vat_due: "VAT to pay (estimate)",
  rp_vat_note: "Worked out from the archived invoices (QR code or typed amount). An estimate to check with the accountant: it does not replace the VAT return filed on the tax portal.",
  rp_procs: "Per process", rp_cats: "Expenses by category", rp_none: "No data in this period.",
  rp_missing: "{a} invoice(s) without an amount and {v} without VAT: correct them in Invoices so the figures are complete.", quarter: "Quarter"});
Object.assign(T.fr, {invoices: "Factures", reports: "Rapports", inv_add: "Ajouter des factures", inv_to_accountant: "Envoyer au comptable", inv_all_kinds: "Dépenses et recettes",
  inv_all_procs: "Tous les dossiers", inv_no_proc: "Sans dossier (facture générale)", inv_general: "général", inv_search: "Chercher fournisseur, client, n.º fiscal, n.º",
  inv_party: "Fournisseur / client", inv_number: "N.º de facture", inv_total: "Total", inv_vat: "TVA", inv_client: "Client", inv_kind: "Type",
  inv_none: "Aucune facture sur cette période.", inv_none_proc: "Aucune facture liée à ce dossier.", inv_edit: "Corriger la facture",
  inv_edit_help: "Le fichier ne change pas ; si le nom, la date ou le type changent, les copies sont renommées.",
  inv_help: "Chaque facture va dans Comptabilité/année/mois (Dépenses ou Recettes) pour le comptable, et dans le dossier du fournisseur ou client. Liée à un dossier, elle y apparaît aussi.",
  inv_proc_help: "Une facture peut n'avoir aucun dossier : loyer du bureau, téléphone, carburant.",
  inv_from_qr: "Données lues dans le code QR de la facture (AT).", comm_invoiced: "Commission facturée",
  ia_import: "Importer depuis Invoice Archive", ia_import_q: "Copier les {n} factures d'Invoice Archive dans ce programme ? Invoice Archive reste tel quel ; celles déjà présentes sont ignorées.",
  ia_importing: "Import {a} sur {b}...", ia_imported: "{n} factures importées, {d} existaient déjà.", ia_errors: "en erreur", err_ia_none: "Invoice Archive est introuvable sur cet ordinateur.",
  rp_year_all: "Année entière", rp_excel: "Exporter Excel", rp_vat: "TVA par trimestre (estimation)", rp_vat_out: "TVA collectée", rp_vat_in: "TVA déductible", rp_vat_due: "TVA à payer (estimation)",
  rp_vat_note: "Calculée à partir des factures archivées. Estimation à vérifier avec le comptable : elle ne remplace pas la déclaration de TVA.",
  rp_procs: "Par dossier", rp_cats: "Dépenses par catégorie", rp_none: "Pas de données sur cette période.",
  rp_missing: "{a} facture(s) sans montant et {v} sans TVA : corrigez-les dans Factures pour des chiffres complets.", quarter: "Trimestre"});
Object.assign(T.es, {invoices: "Facturas", reports: "Informes", inv_add: "Añadir facturas", inv_to_accountant: "Enviar al gestor", inv_all_kinds: "Gastos e ingresos",
  inv_all_procs: "Todos los procesos", inv_no_proc: "Sin proceso (factura general)", inv_general: "general", inv_search: "Buscar proveedor, cliente, NIF, n.º",
  inv_party: "Proveedor / cliente", inv_number: "N.º de factura", inv_total: "Total", inv_vat: "IVA", inv_client: "Cliente", inv_kind: "Tipo",
  inv_none: "Ninguna factura en este periodo.", inv_none_proc: "Aún no hay facturas vinculadas a este proceso.", inv_edit: "Corregir factura",
  inv_edit_help: "El archivo no cambia; si cambian el nombre, la fecha o el tipo, las copias se renombran.",
  inv_help: "Cada factura va a Contabilidad/año/mes (Gastos o Ingresos) para el gestor, y a la carpeta del proveedor o cliente. Vinculada a un proceso, aparece también allí.",
  inv_proc_help: "Una factura puede no tener proceso: alquiler de la oficina, teléfono, combustible.",
  inv_from_qr: "Datos leídos del código QR de la factura (AT).", comm_invoiced: "Comisión facturada",
  ia_import: "Importar de Invoice Archive", ia_import_q: "¿Copiar las {n} facturas de Invoice Archive a este programa? Invoice Archive queda como está; las que ya estén aquí se saltan.",
  ia_importing: "Importando {a} de {b}...", ia_imported: "{n} facturas importadas, {d} ya estaban.", ia_errors: "con error", err_ia_none: "No se encontró Invoice Archive en este ordenador.",
  rp_year_all: "Año entero", rp_excel: "Exportar Excel", rp_vat: "IVA por trimestre (estimación)", rp_vat_out: "IVA repercutido", rp_vat_in: "IVA deducible", rp_vat_due: "IVA a pagar (estimación)",
  rp_vat_note: "Calculado a partir de las facturas archivadas. Estimación para comprobar con el gestor: no sustituye la declaración de IVA.",
  rp_procs: "Por proceso", rp_cats: "Gastos por categoría", rp_none: "Sin datos en este periodo.",
  rp_missing: "{a} factura(s) sin importe y {v} sin IVA: corríjalas en Facturas para que las cifras estén completas.", quarter: "Trimestre"});
Object.assign(T.pt, {exp_v4_help: "Despesas com fatura: junte-as em Faturas ou com + Juntar faturas abaixo; ficam ligadas a este processo e vão para o contabilista. As despesas desta lista são as registadas sem fatura."});
Object.assign(T.en, {exp_v4_help: "Expenses with an invoice: add them in Invoices or with + Add invoices below; they stay linked to this process and go to the accountant. This list holds expenses recorded without an invoice."});
Object.assign(T.fr, {exp_v4_help: "Dépenses avec facture : ajoutez-les dans Factures ou avec + Ajouter des factures ci-dessous ; elles restent liées au dossier et vont au comptable. Cette liste contient les dépenses sans facture."});
Object.assign(T.es, {exp_v4_help: "Gastos con factura: añádalos en Facturas o con + Añadir facturas abajo; quedan vinculados al proceso y van al gestor. Esta lista recoge los gastos sin factura."});
Object.assign(T.pt, {rp_net: "Valores sem IVA (quando a fatura indica o IVA); as despesas registadas sem fatura contam pelo valor pago."});
Object.assign(T.en, {rp_net: "Amounts without VAT (when the invoice states it); expenses recorded without an invoice count at the amount paid."});
Object.assign(T.fr, {rp_net: "Montants hors TVA (quand la facture l'indique) ; les dépenses sans facture comptent au montant payé."});
Object.assign(T.es, {rp_net: "Importes sin IVA (cuando la factura lo indica); los gastos sin factura cuentan por lo pagado."});
Object.assign(T.pt, {inv_not_invoice: "Não é uma fatura"}); Object.assign(T.en, {inv_not_invoice: "Not an invoice"});
Object.assign(T.fr, {inv_not_invoice: "Ce n'est pas une facture"}); Object.assign(T.es, {inv_not_invoice: "No es una factura"});
/* V4.1: managed rentals */
Object.assign(T.pt, {rentals: "Rendas", address: "Morada", place: "Localidade", yes: "Sim",
  ms_paid: "Paga", ms_partial: "Parcial", ms_late: "Em atraso", ms_due: "Por receber", ms_partial_late: "Parcial, em atraso",
  rc_condominium: "Condomínio", rc_repairs: "Reparações e manutenção", rc_insurance: "Seguro", rc_imi: "IMI e impostos", rc_utilities: "Água, luz, gás e comunicações",
  rc_fees: "Taxas e certidões", rc_other_exp: "Outra despesa", rc_other_inc: "Outra receita", rc_deposit: "Caução",
  rt_new: "Novo arrendamento gerido", rt_edit: "Editar arrendamento", rt_report: "Relatório ao proprietário", rt_search: "Procurar por referência, morada, proprietário ou inquilino",
  rt_all_owners: "Todos os proprietários", rt_show_ended: "Mostrar terminados", rt_rents_month: "Rendas por mês", rt_late_count: "Arrendamentos com atraso",
  rt_owed: "Em atraso", rt_leases_alert: "Contratos a terminar", rt_ref: "Referência", rt_property: "Imóvel", rt_owner: "Proprietário", rt_tenant: "Inquilino",
  rt_rent: "Renda", rt_this_month: "Este mês", rt_lease_to: "Contrato até", rt_ended: "Terminado", rt_months_late: "meses em atraso",
  rt_notice_soon: "Prazo de aviso", rt_end_soon: "Termina em breve", rt_lease_over: "Contrato terminado",
  rt_none: "Ainda não há arrendamentos geridos. Crie um aqui ou a partir de um processo de arrendamento.", rt_none_match: "Nenhum arrendamento corresponde à procura.",
  rt_help: "As rendas e as despesas do proprietário são dinheiro do proprietário: não contam nas Faturas nem nos Relatórios. Só os honorários de gestão, faturados no programa certificado, são receita da agência.",
  rt_add_docs: "Juntar documentos", rt_received_year: "Recebido em {y}", rt_expenses_year: "Despesas em {y}", rt_rents: "Rendas", rt_due_day: "Vence ao dia {d}",
  rt_month: "Mês", rt_paid: "Recebido", rt_receipt: "Recibo", rt_state: "Situação", rt_no_receipt: "Falta recibo", rt_mark_paid: "Paga",
  rt_no_months: "Os meses aparecem a partir do início do contrato.", rt_receipt_help: "O recibo de renda eletrónico é emitido pelo senhorio no Portal das Finanças. Aqui fica só marcado se foi emitido.",
  rt_moves: "Despesas e receitas", rt_expense: "Despesa", rt_other_income: "Outra receita", rt_no_moves: "Sem despesas nem outras receitas.",
  rt_moves_help: "Uma fatura do condomínio ou de uma reparação junta em \"Juntar documentos\" entra aqui com o valor lido.",
  rt_lease: "Contrato e gestão", rt_period: "Período", rt_notice: "Aviso", rt_notice_days: "{n} dias antes do fim", rt_deposit: "Caução", rt_fee: "Honorários",
  rt_fee_of_rent: "da renda recebida", rt_per_month: "por mês", rt_fee_none: "Sem honorários", rt_money_flow: "A renda é paga", rt_to_me: "à agência, que transfere ao proprietário",
  rt_to_owner: "diretamente ao proprietário", rt_docs: "Documentos", rt_fee_invoice: "Fatura de honorários", rt_no_docs: "Sem documentos.",
  rt_reports_sent: "Relatórios ao proprietário", rt_no_reports: "Ainda não foi feito nenhum relatório.", rt_end: "Terminar a gestão", rt_reopen: "Retomar a gestão",
  rt_end_q: "Terminar a gestão deste arrendamento? Deixa de contar rendas a partir de agora. Os documentos e relatórios ficam.",
  rt_paid_ok: "Renda marcada como paga", rt_paid_date: "Data do pagamento", rt_receipt_issued: "Recibo emitido", rt_amount: "Valor", rt_desc: "Descrição",
  rt_move_file_help: "Tem a fatura? \"Com fatura\" junta o ficheiro e lê o valor.", rt_with_invoice: "Com fatura",
  rt_owner_l: "Proprietário", rt_due_day_l: "Dia de pagamento", rt_start: "Início do contrato", rt_end_date: "Fim do contrato", rt_notice_l: "Aviso (dias antes do fim)",
  rt_fee_pct: "Percentagem da renda", rt_fee_fixed: "Valor fixo por mês", rt_fee_pct_v: "Percentagem (%)", rt_fee_eur: "Valor por mês (€)", rt_fee_vat: "IVA sobre honorários (%)",
  rt_year: "Ano", rt_received: "Rendas recebidas", rt_expenses: "Despesas", rt_to_transfer: "A transferir", rt_balance: "Saldo",
  rt_no_rentals_period: "Sem arrendamentos neste período", rt_report_note: "Observações", rt_report_note_ph: "Aparece no relatório (opcional)",
  rt_attach: "Juntar as faturas das despesas no fim do PDF", rt_make_report: "Fazer relatório", rt_report_done: "Relatório {n} feito",
  rt_open_pdf: "Abrir PDF", rt_open_word: "Abrir no Word", rt_late_badge: "Arrendamentos com renda em atraso",
  rt_mgmt: "Gestão do arrendamento", rt_mgmt_on: "Gerido em Rendas: {r}", rt_open: "Abrir em Rendas",
  rt_mgmt_help: "Se a agência vai gerir este arrendamento (receber rendas, pagar despesas, relatório ao proprietário):", rt_start_mgmt: "Começar gestão",
  rt_q_expense_help: "Despesa do proprietário: fica no arrendamento e no relatório, não vai para a contabilidade da agência.",
  rt_q_fee_help: "Fatura de honorários emitida pela agência: receita da agência, ligada a este arrendamento.",
  rt_q_doc_help: "Fica na pasta deste arrendamento.", rt_cat_auto: "Automática",
  rt_set_title: "Rendas: relatório ao proprietário", rt_set_help: "O relatório sai de um modelo Word. Descarregue-o, mude textos, letra ou cores no Word e volte a pô-lo aqui. Os campos entre parêntesis retos ([PROPRIETARIO], [PERIODO], [TABELAS]...) são preenchidos pelo programa.",
  rt_set_header: "Cabeçalho da agência (logótipo à esquerda, contactos à direita), se o modelo não tiver o seu", rt_tpl_get: "Descarregar o modelo", rt_tpl_put: "Usar um modelo alterado",
  rt_tpl_reset: "Voltar ao modelo original", rt_tpl_reset_q: "Voltar ao modelo original do relatório? O modelo alterado deixa de ser usado.", rt_tpl_saved: "Modelo guardado: os próximos relatórios usam-no",
  need_total: "falta o valor", err_rent: "Falta o valor da renda", err_rent_address: "Falta a morada", err_rent_start: "Falta a data de início do contrato",
  err_rent_end: "O fim do contrato é antes do início", err_rent_owner: "Escolha o proprietário", err_no_rentals: "Este proprietário não tem arrendamentos neste período",
  err_tpl_tables: "O modelo tem de ter [TABELAS] numa linha", err_tpl_docx: "Não é um ficheiro Word (.docx)"});
Object.assign(T.en, {rentals: "Rentals", address: "Address", place: "Town", yes: "Yes",
  ms_paid: "Paid", ms_partial: "Partial", ms_late: "Late", ms_due: "Due", ms_partial_late: "Partial, late",
  rc_condominium: "Condominium", rc_repairs: "Repairs and upkeep", rc_insurance: "Insurance", rc_imi: "Property tax (IMI)", rc_utilities: "Water, power, gas and telecoms",
  rc_fees: "Fees and certificates", rc_other_exp: "Other expense", rc_other_inc: "Other income", rc_deposit: "Deposit",
  rt_new: "New managed rental", rt_edit: "Edit rental", rt_report: "Owner report", rt_search: "Search by reference, address, owner or tenant",
  rt_all_owners: "All owners", rt_show_ended: "Show ended", rt_rents_month: "Rent per month", rt_late_count: "Rentals in arrears",
  rt_owed: "In arrears", rt_leases_alert: "Leases ending", rt_ref: "Reference", rt_property: "Property", rt_owner: "Owner", rt_tenant: "Tenant",
  rt_rent: "Rent", rt_this_month: "This month", rt_lease_to: "Lease until", rt_ended: "Ended", rt_months_late: "months late",
  rt_notice_soon: "Notice deadline", rt_end_soon: "Ends soon", rt_lease_over: "Lease ended",
  rt_none: "No managed rentals yet. Create one here or from a rental process.", rt_none_match: "No rental matches the search.",
  rt_help: "Rent and the owner's expenses are the owner's money: they do not count in Invoices or Reports. Only the management fee, invoiced in the certified program, is the agency's income.",
  rt_add_docs: "Add documents", rt_received_year: "Received in {y}", rt_expenses_year: "Expenses in {y}", rt_rents: "Rent", rt_due_day: "Due on day {d}",
  rt_month: "Month", rt_paid: "Received", rt_receipt: "Receipt", rt_state: "Status", rt_no_receipt: "No receipt", rt_mark_paid: "Paid",
  rt_no_months: "Months appear from the start of the lease.", rt_receipt_help: "The electronic rent receipt is issued by the landlord on Portal das Finanças. Here it is only marked as issued.",
  rt_moves: "Expenses and income", rt_expense: "Expense", rt_other_income: "Other income", rt_no_moves: "No expenses or other income.",
  rt_moves_help: "A condominium or repair invoice added with \"Add documents\" comes in here with the amount read from it.",
  rt_lease: "Lease and management", rt_period: "Period", rt_notice: "Notice", rt_notice_days: "{n} days before the end", rt_deposit: "Deposit", rt_fee: "Fee",
  rt_fee_of_rent: "of rent received", rt_per_month: "per month", rt_fee_none: "No fee", rt_money_flow: "Rent is paid", rt_to_me: "to the agency, which transfers it to the owner",
  rt_to_owner: "straight to the owner", rt_docs: "Documents", rt_fee_invoice: "Fee invoice", rt_no_docs: "No documents.",
  rt_reports_sent: "Owner reports", rt_no_reports: "No report made yet.", rt_end: "End management", rt_reopen: "Resume management",
  rt_end_q: "End the management of this rental? Rent is no longer counted from now on. Documents and reports stay.",
  rt_paid_ok: "Rent marked as paid", rt_paid_date: "Payment date", rt_receipt_issued: "Receipt issued", rt_amount: "Amount", rt_desc: "Description",
  rt_move_file_help: "Have the invoice? \"With invoice\" adds the file and reads the amount.", rt_with_invoice: "With invoice",
  rt_owner_l: "Owner", rt_due_day_l: "Payment day", rt_start: "Lease start", rt_end_date: "Lease end", rt_notice_l: "Notice (days before the end)",
  rt_fee_pct: "Percentage of rent", rt_fee_fixed: "Fixed amount per month", rt_fee_pct_v: "Percentage (%)", rt_fee_eur: "Amount per month (€)", rt_fee_vat: "VAT on the fee (%)",
  rt_year: "Year", rt_received: "Rent received", rt_expenses: "Expenses", rt_to_transfer: "To transfer", rt_balance: "Balance",
  rt_no_rentals_period: "No rentals in this period", rt_report_note: "Notes", rt_report_note_ph: "Shown in the report (optional)",
  rt_attach: "Add the expense invoices at the end of the PDF", rt_make_report: "Make report", rt_report_done: "Report {n} made",
  rt_open_pdf: "Open PDF", rt_open_word: "Open in Word", rt_late_badge: "Rentals with rent in arrears",
  rt_mgmt: "Rental management", rt_mgmt_on: "Managed in Rentals: {r}", rt_open: "Open in Rentals",
  rt_mgmt_help: "If the agency will manage this rental (collect rent, pay expenses, report to the owner):", rt_start_mgmt: "Start management",
  rt_q_expense_help: "Owner's expense: kept with the rental and in the report, not sent to the agency's accountant.",
  rt_q_fee_help: "Fee invoice issued by the agency: the agency's income, linked to this rental.",
  rt_q_doc_help: "Kept in this rental's folder.", rt_cat_auto: "Automatic",
  rt_set_title: "Rentals: owner report", rt_set_help: "The report comes from a Word template. Download it, change wording, fonts or colours in Word and put it back here. Fields in square brackets ([PROPRIETARIO], [PERIODO], [TABELAS]...) are filled in by the program.",
  rt_set_header: "Agency header (logo on the left, contacts on the right), when the template has none of its own", rt_tpl_get: "Download the template", rt_tpl_put: "Use a changed template",
  rt_tpl_reset: "Back to the original template", rt_tpl_reset_q: "Go back to the original report template? The changed one is no longer used.", rt_tpl_saved: "Template saved: the next reports use it",
  need_total: "amount missing", err_rent: "Rent amount missing", err_rent_address: "Address missing", err_rent_start: "Lease start date missing",
  err_rent_end: "The lease ends before it starts", err_rent_owner: "Choose the owner", err_no_rentals: "This owner has no rentals in this period",
  err_tpl_tables: "The template needs [TABELAS] on a line", err_tpl_docx: "Not a Word file (.docx)"});
Object.assign(T.fr, {rentals: "Loyers", address: "Adresse", place: "Localité", yes: "Oui",
  ms_paid: "Payé", ms_partial: "Partiel", ms_late: "En retard", ms_due: "À recevoir", ms_partial_late: "Partiel, en retard",
  rc_condominium: "Copropriété", rc_repairs: "Réparations et entretien", rc_insurance: "Assurance", rc_imi: "Taxe foncière (IMI)", rc_utilities: "Eau, électricité, gaz et télécoms",
  rc_fees: "Frais et certificats", rc_other_exp: "Autre dépense", rc_other_inc: "Autre recette", rc_deposit: "Caution",
  rt_new: "Nouvelle location gérée", rt_edit: "Modifier la location", rt_report: "Rapport au propriétaire", rt_search: "Chercher par référence, adresse, propriétaire ou locataire",
  rt_all_owners: "Tous les propriétaires", rt_show_ended: "Afficher les terminées", rt_rents_month: "Loyers par mois", rt_late_count: "Locations en retard",
  rt_owed: "Impayés", rt_leases_alert: "Baux qui se terminent", rt_ref: "Référence", rt_property: "Bien", rt_owner: "Propriétaire", rt_tenant: "Locataire",
  rt_rent: "Loyer", rt_this_month: "Ce mois", rt_lease_to: "Bail jusqu'au", rt_ended: "Terminée", rt_months_late: "mois de retard",
  rt_notice_soon: "Délai de préavis", rt_end_soon: "Se termine bientôt", rt_lease_over: "Bail terminé",
  rt_none: "Pas encore de location gérée. Créez-en une ici ou depuis un dossier de location.", rt_none_match: "Aucune location ne correspond à la recherche.",
  rt_help: "Les loyers et les dépenses du propriétaire sont l'argent du propriétaire : ils ne comptent ni dans Factures ni dans Rapports. Seuls les honoraires de gestion, facturés dans le logiciel certifié, sont une recette de l'agence.",
  rt_add_docs: "Ajouter des documents", rt_received_year: "Reçu en {y}", rt_expenses_year: "Dépenses en {y}", rt_rents: "Loyers", rt_due_day: "Échéance le {d}",
  rt_month: "Mois", rt_paid: "Reçu", rt_receipt: "Quittance", rt_state: "Situation", rt_no_receipt: "Sans quittance", rt_mark_paid: "Payé",
  rt_no_months: "Les mois apparaissent à partir du début du bail.", rt_receipt_help: "Le reçu de loyer électronique est émis par le bailleur sur le Portal das Finanças. Ici, il est seulement marqué comme émis.",
  rt_moves: "Dépenses et recettes", rt_expense: "Dépense", rt_other_income: "Autre recette", rt_no_moves: "Aucune dépense ni autre recette.",
  rt_moves_help: "Une facture de copropriété ou de réparation ajoutée avec « Ajouter des documents » arrive ici avec le montant lu.",
  rt_lease: "Bail et gestion", rt_period: "Période", rt_notice: "Préavis", rt_notice_days: "{n} jours avant la fin", rt_deposit: "Caution", rt_fee: "Honoraires",
  rt_fee_of_rent: "des loyers reçus", rt_per_month: "par mois", rt_fee_none: "Sans honoraires", rt_money_flow: "Le loyer est payé", rt_to_me: "à l'agence, qui le vire au propriétaire",
  rt_to_owner: "directement au propriétaire", rt_docs: "Documents", rt_fee_invoice: "Facture d'honoraires", rt_no_docs: "Aucun document.",
  rt_reports_sent: "Rapports au propriétaire", rt_no_reports: "Aucun rapport pour l'instant.", rt_end: "Terminer la gestion", rt_reopen: "Reprendre la gestion",
  rt_end_q: "Terminer la gestion de cette location ? Les loyers ne sont plus comptés à partir de maintenant. Les documents et rapports restent.",
  rt_paid_ok: "Loyer marqué comme payé", rt_paid_date: "Date du paiement", rt_receipt_issued: "Quittance émise", rt_amount: "Montant", rt_desc: "Description",
  rt_move_file_help: "Vous avez la facture ? « Avec facture » ajoute le fichier et lit le montant.", rt_with_invoice: "Avec facture",
  rt_owner_l: "Propriétaire", rt_due_day_l: "Jour de paiement", rt_start: "Début du bail", rt_end_date: "Fin du bail", rt_notice_l: "Préavis (jours avant la fin)",
  rt_fee_pct: "Pourcentage du loyer", rt_fee_fixed: "Montant fixe par mois", rt_fee_pct_v: "Pourcentage (%)", rt_fee_eur: "Montant par mois (€)", rt_fee_vat: "TVA sur honoraires (%)",
  rt_year: "Année", rt_received: "Loyers reçus", rt_expenses: "Dépenses", rt_to_transfer: "À virer", rt_balance: "Solde",
  rt_no_rentals_period: "Aucune location sur cette période", rt_report_note: "Remarques", rt_report_note_ph: "Figure dans le rapport (facultatif)",
  rt_attach: "Ajouter les factures des dépenses à la fin du PDF", rt_make_report: "Faire le rapport", rt_report_done: "Rapport {n} fait",
  rt_open_pdf: "Ouvrir le PDF", rt_open_word: "Ouvrir dans Word", rt_late_badge: "Locations avec loyer en retard",
  rt_mgmt: "Gestion de la location", rt_mgmt_on: "Gérée dans Loyers : {r}", rt_open: "Ouvrir dans Loyers",
  rt_mgmt_help: "Si l'agence gère cette location (encaisser les loyers, payer les dépenses, rapport au propriétaire) :", rt_start_mgmt: "Commencer la gestion",
  rt_q_expense_help: "Dépense du propriétaire : reste avec la location et dans le rapport, ne va pas au comptable de l'agence.",
  rt_q_fee_help: "Facture d'honoraires émise par l'agence : recette de l'agence, liée à cette location.",
  rt_q_doc_help: "Rangé dans le dossier de cette location.", rt_cat_auto: "Automatique",
  rt_set_title: "Loyers : rapport au propriétaire", rt_set_help: "Le rapport vient d'un modèle Word. Téléchargez-le, changez textes, polices ou couleurs dans Word et remettez-le ici. Les champs entre crochets ([PROPRIETARIO], [PERIODO], [TABELAS]...) sont remplis par le programme.",
  rt_set_header: "En-tête de l'agence (logo à gauche, coordonnées à droite), si le modèle n'en a pas", rt_tpl_get: "Télécharger le modèle", rt_tpl_put: "Utiliser un modèle modifié",
  rt_tpl_reset: "Revenir au modèle d'origine", rt_tpl_reset_q: "Revenir au modèle d'origine du rapport ? Le modèle modifié n'est plus utilisé.", rt_tpl_saved: "Modèle enregistré : les prochains rapports l'utilisent",
  need_total: "montant manquant", err_rent: "Montant du loyer manquant", err_rent_address: "Adresse manquante", err_rent_start: "Date de début du bail manquante",
  err_rent_end: "La fin du bail est avant le début", err_rent_owner: "Choisissez le propriétaire", err_no_rentals: "Ce propriétaire n'a pas de location sur cette période",
  err_tpl_tables: "Le modèle doit contenir [TABELAS] sur une ligne", err_tpl_docx: "Ce n'est pas un fichier Word (.docx)"});
Object.assign(T.es, {rentals: "Rentas", address: "Dirección", place: "Localidad", yes: "Sí",
  ms_paid: "Pagada", ms_partial: "Parcial", ms_late: "Atrasada", ms_due: "Por cobrar", ms_partial_late: "Parcial, atrasada",
  rc_condominium: "Comunidad", rc_repairs: "Reparaciones y mantenimiento", rc_insurance: "Seguro", rc_imi: "IMI e impuestos", rc_utilities: "Agua, luz, gas y telecomunicaciones",
  rc_fees: "Tasas y certificados", rc_other_exp: "Otro gasto", rc_other_inc: "Otro ingreso", rc_deposit: "Fianza",
  rt_new: "Nuevo alquiler gestionado", rt_edit: "Editar alquiler", rt_report: "Informe al propietario", rt_search: "Buscar por referencia, dirección, propietario o inquilino",
  rt_all_owners: "Todos los propietarios", rt_show_ended: "Mostrar terminados", rt_rents_month: "Rentas al mes", rt_late_count: "Alquileres con atraso",
  rt_owed: "Pendiente", rt_leases_alert: "Contratos que terminan", rt_ref: "Referencia", rt_property: "Inmueble", rt_owner: "Propietario", rt_tenant: "Inquilino",
  rt_rent: "Renta", rt_this_month: "Este mes", rt_lease_to: "Contrato hasta", rt_ended: "Terminado", rt_months_late: "meses de atraso",
  rt_notice_soon: "Plazo de preaviso", rt_end_soon: "Termina pronto", rt_lease_over: "Contrato terminado",
  rt_none: "Aún no hay alquileres gestionados. Cree uno aquí o desde un proceso de alquiler.", rt_none_match: "Ningún alquiler coincide con la búsqueda.",
  rt_help: "Las rentas y los gastos del propietario son dinero del propietario: no cuentan en Facturas ni en Informes. Solo los honorarios de gestión, facturados en el programa certificado, son ingreso de la agencia.",
  rt_add_docs: "Añadir documentos", rt_received_year: "Cobrado en {y}", rt_expenses_year: "Gastos en {y}", rt_rents: "Rentas", rt_due_day: "Vence el día {d}",
  rt_month: "Mes", rt_paid: "Cobrado", rt_receipt: "Recibo", rt_state: "Situación", rt_no_receipt: "Sin recibo", rt_mark_paid: "Pagada",
  rt_no_months: "Los meses aparecen desde el inicio del contrato.", rt_receipt_help: "El recibo de renta electrónico lo emite el arrendador en el Portal das Finanças. Aquí solo se marca si se emitió.",
  rt_moves: "Gastos e ingresos", rt_expense: "Gasto", rt_other_income: "Otro ingreso", rt_no_moves: "Sin gastos ni otros ingresos.",
  rt_moves_help: "Una factura de la comunidad o de una reparación añadida con \"Añadir documentos\" entra aquí con el importe leído.",
  rt_lease: "Contrato y gestión", rt_period: "Periodo", rt_notice: "Preaviso", rt_notice_days: "{n} días antes del fin", rt_deposit: "Fianza", rt_fee: "Honorarios",
  rt_fee_of_rent: "de la renta cobrada", rt_per_month: "al mes", rt_fee_none: "Sin honorarios", rt_money_flow: "La renta se paga", rt_to_me: "a la agencia, que la transfiere al propietario",
  rt_to_owner: "directamente al propietario", rt_docs: "Documentos", rt_fee_invoice: "Factura de honorarios", rt_no_docs: "Sin documentos.",
  rt_reports_sent: "Informes al propietario", rt_no_reports: "Aún no se ha hecho ningún informe.", rt_end: "Terminar la gestión", rt_reopen: "Retomar la gestión",
  rt_end_q: "¿Terminar la gestión de este alquiler? Las rentas dejan de contarse desde ahora. Los documentos e informes se quedan.",
  rt_paid_ok: "Renta marcada como pagada", rt_paid_date: "Fecha de pago", rt_receipt_issued: "Recibo emitido", rt_amount: "Importe", rt_desc: "Descripción",
  rt_move_file_help: "¿Tiene la factura? \"Con factura\" añade el archivo y lee el importe.", rt_with_invoice: "Con factura",
  rt_owner_l: "Propietario", rt_due_day_l: "Día de pago", rt_start: "Inicio del contrato", rt_end_date: "Fin del contrato", rt_notice_l: "Preaviso (días antes del fin)",
  rt_fee_pct: "Porcentaje de la renta", rt_fee_fixed: "Importe fijo al mes", rt_fee_pct_v: "Porcentaje (%)", rt_fee_eur: "Importe al mes (€)", rt_fee_vat: "IVA sobre honorarios (%)",
  rt_year: "Año", rt_received: "Rentas cobradas", rt_expenses: "Gastos", rt_to_transfer: "A transferir", rt_balance: "Saldo",
  rt_no_rentals_period: "Sin alquileres en este periodo", rt_report_note: "Observaciones", rt_report_note_ph: "Aparece en el informe (opcional)",
  rt_attach: "Añadir las facturas de los gastos al final del PDF", rt_make_report: "Hacer informe", rt_report_done: "Informe {n} hecho",
  rt_open_pdf: "Abrir PDF", rt_open_word: "Abrir en Word", rt_late_badge: "Alquileres con renta atrasada",
  rt_mgmt: "Gestión del alquiler", rt_mgmt_on: "Gestionado en Rentas: {r}", rt_open: "Abrir en Rentas",
  rt_mgmt_help: "Si la agencia va a gestionar este alquiler (cobrar rentas, pagar gastos, informe al propietario):", rt_start_mgmt: "Empezar gestión",
  rt_q_expense_help: "Gasto del propietario: queda en el alquiler y en el informe, no va a la contabilidad de la agencia.",
  rt_q_fee_help: "Factura de honorarios emitida por la agencia: ingreso de la agencia, vinculado a este alquiler.",
  rt_q_doc_help: "Se guarda en la carpeta de este alquiler.", rt_cat_auto: "Automática",
  rt_set_title: "Rentas: informe al propietario", rt_set_help: "El informe sale de una plantilla Word. Descárguela, cambie textos, letra o colores en Word y vuelva a ponerla aquí. Los campos entre corchetes ([PROPRIETARIO], [PERIODO], [TABELAS]...) los rellena el programa.",
  rt_set_header: "Encabezado de la agencia (logotipo a la izquierda, contactos a la derecha), si la plantilla no tiene uno propio", rt_tpl_get: "Descargar la plantilla", rt_tpl_put: "Usar una plantilla cambiada",
  rt_tpl_reset: "Volver a la plantilla original", rt_tpl_reset_q: "¿Volver a la plantilla original del informe? La plantilla cambiada deja de usarse.", rt_tpl_saved: "Plantilla guardada: los próximos informes la usan",
  need_total: "falta el importe", err_rent: "Falta el importe de la renta", err_rent_address: "Falta la dirección", err_rent_start: "Falta la fecha de inicio del contrato",
  err_rent_end: "El fin del contrato es anterior al inicio", err_rent_owner: "Elija el propietario", err_no_rentals: "Este propietario no tiene alquileres en este periodo",
  err_tpl_tables: "La plantilla necesita [TABELAS] en una línea", err_tpl_docx: "No es un archivo Word (.docx)"});
/* V4.1: shorter labels, so no field label takes two lines */
Object.assign(T.pt, {set_alert_days: "Aviso antes de expirar (dias)", set_prop_pattern: "Nome dos documentos", co_ral: "Resolução de litígios (se aderiu)"});
Object.assign(T.en, {set_alert_days: "Warn before expiry (days)", set_prop_pattern: "Document names", co_ral: "Dispute resolution (if joined)"});
Object.assign(T.fr, {set_alert_days: "Alerte avant expiration (jours)", set_prop_pattern: "Nom des documents", co_ral: "Règlement des litiges (si adhérent)"});
Object.assign(T.es, {set_alert_days: "Aviso antes de caducar (días)", set_prop_pattern: "Nombre de los documentos", co_ral: "Resolución de litigios (si se adhirió)"});
Object.assign(T.pt, {rt_to_me: "À agência, que transfere", rt_to_owner: "Diretamente ao proprietário", rt_mark_paid: "Marcar paga"});
Object.assign(T.en, {rt_to_me: "To the agency, which transfers it", rt_to_owner: "Straight to the owner", rt_mark_paid: "Mark paid"});
Object.assign(T.fr, {rt_to_me: "À l'agence, qui le vire", rt_to_owner: "Directement au propriétaire", rt_mark_paid: "Marquer payé"});
Object.assign(T.es, {rt_to_me: "A la agencia, que la transfiere", rt_to_owner: "Directamente al propietario", rt_mark_paid: "Marcar pagada"});
/* V4.1.1: one company */
Object.assign(T.pt, {set_filing: "Arquivar", set_companies_more: "Empresas da contabilidade", co_h_acc: "Contabilista", co_acc_name: "Nome do contabilista", co_acc_email: "Email do contabilista", co_acc_line: "Contabilista"});
Object.assign(T.en, {set_filing: "Filing", set_companies_more: "Accounting companies", co_h_acc: "Accountant", co_acc_name: "Accountant's name", co_acc_email: "Accountant's email", co_acc_line: "Accountant"});
Object.assign(T.fr, {set_filing: "Classement", set_companies_more: "Sociétés de la comptabilité", co_h_acc: "Comptable", co_acc_name: "Nom du comptable", co_acc_email: "E-mail du comptable", co_acc_line: "Comptable"});
Object.assign(T.es, {set_filing: "Archivo", set_companies_more: "Empresas de la contabilidad", co_h_acc: "Contable", co_acc_name: "Nombre del contable", co_acc_email: "Email del contable", co_acc_line: "Contable"});

// ---------------------------------------------------------------- Property Investor: a property company that buys,
// renovates and sells (Revenda) or buys and lets by units (Arrendamento). A mediation company is a role, never the structure.
Object.assign(T.pt, {
  tab_procs: "Imóveis", processes: "Imóveis", proc_new: "Novo imóvel", proc_old: "Organizar imóvel antigo", proc_edit: "Editar imóvel",
  board_search2: "Procurar referência, morada, vendedor, comprador, artigo, ano", closed_none: "Ainda não há imóveis arquivados.", board_none: "Nenhum imóvel encontrado.",
  proc_old_help: "Para um imóvel que já avançou ou terminou: escolha a etapa a que chegou. As tarefas das etapas anteriores ficam feitas.",
  prop_form_help: "Com o artigo matricial e a descrição predial o programa reconhece sozinho os documentos deste imóvel. A referência e a morada dão o nome à pasta.",
  biz_flip: "Revenda", biz_hold: "Arrendamento", biz_card: "Tipos de operação e referências", biz_add: "Novo tipo de operação",
  biz_help: "Cada tipo tem a sua contagem, que recomeça todos os anos: {x}. Mudar uma palavra só vale para os imóveis novos; as referências já dadas nunca mudam.",
  biz_add_help: "Um tipo novo (Construção, Terreno...) tem a sua própria referência e segue as etapas e os documentos de um tipo que já existe.",
  co_h_ref: "Referências dos imóveis", co_ref_help: "Cada imóvel novo recebe a próxima referência, por exemplo {x}. A contagem recomeça cada ano.",
  role_owner: "Vendedor", role_buyer: "Comprador", role_tenant: "Inquilino", role_mediator: "Mediadora", role_architect: "Arquiteto", role_contractor: "Empreiteiro",
  prop_seller: "Vendedor (a quem compramos)", prop_owner_tax: "NIF do vendedor",
  tab_finance: "Contas", handled_by: "Tratado por", hand_company: "Nós", hand_mediator: "Mediadora", hand_both: "Nós e a mediadora",
  prov_label: "Entregue por", prov_from: "Entregue por: {p}", ask_to: "Pedir a: {p}",
  prov_company: "Nós", prov_mediator: "Mediadora", prov_seller: "Vendedor", prov_buyer: "Comprador", prov_architect: "Arquiteto", prov_contractor: "Empreiteiro",
  prov_camara: "Câmara", prov_notary: "Notário ou solicitador", prov_bank: "Banco", prov_accountant: "Contabilista", prov_other: "Outro",
  req_btn: "Pedir documentos", req_title: "Documentos em falta, por quem os tem",
  req_help: "Tudo o que falta até à etapa seguinte. Copie a lista de cada um e envie-a; o que chegar entra pelo programa como qualquer documento.",
  req_intro: "Para completarmos o nosso processo deste imóvel, precisamos de uma cópia de:", req_thanks: "Obrigado.", req_expired: "fora de validade",
  req_copy: "Copiar a lista", req_mail: "Enviar por e-mail", req_none: "Não falta nenhum documento até à etapa seguinte.",
  req_no_mediator: "Ligue a mediadora ao imóvel (Pessoas, papel Mediadora) para poder enviar a lista por e-mail.", copied: "Copiado",
  fin_invested: "Investido", fin_result: "Resultado", fin_margin_plan: "Margem prevista", fin_roi: "Rentabilidade", fin_days: "Dias de capital investido",
  fin_sale: "Venda", fin_sale_target: "Venda prevista", fin_rents: "Rendas", fin_plan: "Análise da operação", fin_offer: "Preço pedido ou proposta",
  fin_buy_price: "Preço de compra", fin_stamp: "Imposto do Selo (0,8 %)", fin_stamp_help: "estimativa", fin_works_est: "Obra prevista",
  fin_budget_total: "Orçamento de custos", fin_plan_invest: "Investimento previsto", fin_target: "Preço de venda previsto", fin_bought: "Comprado por", fin_sold: "Vendido por",
  fin_plan_help: "O IMT não entra na estimativa: depende do regime de revenda e da tabela do ano. Registe-o como custo quando for pago. Com um orçamento por categoria, o investimento previsto usa o orçamento.",
  fin_budget: "Orçamento e custos reais", fin_budgeted: "Orçamento", fin_spent: "Gasto", fin_left: "Por gastar", fin_budget_save: "Guardar orçamento",
  fin_budget_help: "Escreva o orçamento de cada categoria e guarde. O gasto vem das faturas e despesas ligadas a este imóvel e às suas unidades.",
  fin_rent_received: "Rendas recebidas", fin_al_net: "Alojamento local (líquido)", fin_other_in: "Outras receitas", fin_costs: "Custos", fin_unit: "Unidade",
  fin_vat_help: "Os valores contam com IVA: numa venda de habitação usada (isenta de IVA) a empresa normalmente não o recupera. Confirme o tratamento com o contabilista.",
  fin_resale_until: "Regime de revenda do IMT: vender até {d} ({n} dias). Prazo de {m} meses desde a escritura de compra.",
  fin_resale_met: "Regime de revenda do IMT: vendido dentro do prazo ({d}).", fin_resale_lost: "Regime de revenda do IMT: prazo de {d} ultrapassado. Fale com o contabilista.",
  deal_h: "Compra e venda", deal_buy: "Compra", deal_sale: "Venda", deal_cpcv: "Data do CPCV", deal_deed: "Data da escritura", deal_payment: "Meio de pagamento",
  deal_imt: "IMT", deal_loan: "Financiamento bancário", deal_sale_price: "Preço de venda",
  deal_help: "Estes valores e datas alimentam as Contas, o prazo do IMT e a comunicação ao IMPIC.",
  imt_none: "-", imt_exempt: "Isento à compra (revenda habitual)", imt_refund: "Pago, a pedir de volta após a revenda", imt_paid: "Pago, sem regime de revenda",
  pay_transfer: "Transferência bancária", pay_cheque: "Cheque", pay_loan: "Crédito bancário", pay_mixed: "Misto", pay_other: "Outro",
  units: "Unidades", units_none: "Ainda sem unidades. Um quarto, um apartamento, um lugar de estacionamento ou um alojamento local.", rt_new_unit: "Unidade",
  al_resale: "Prazo de revenda do IMT", al_siba: "SIBA por comunicar: {g}", al_impic: "Comunicação trimestral ao IMPIC",
  ip_title: "IMPIC: comunicação trimestral", ip_excel: "Dados em Excel", ip_mark: "Marcar como comunicado", ip_unmark: "Desmarcar", ip_count: "Operações",
  ip_missing: "Dados em falta", ip_state: "Situação", ip_sent_on: "Comunicado em {d}", ip_to_send: "Por comunicar", ip_nothing: "Nada a comunicar",
  ip_kind: "Operação", ip_party: "Contraparte", ip_value: "Valor", ip_complete: "Completo",
  ip_none: "Sem compras, vendas ou arrendamentos de 2 500 € ou mais neste trimestre.",
  ip_help: "Compras e vendas pela data da escritura; arrendamentos com renda mensal de 2 500 € ou mais pelo início do contrato. O Excel reúne os dados para preencher a comunicação no portal do IMPIC; confirme cada campo no formulário oficial.",
  ip_mark_q: "Ainda há dados em falta. Marcar o trimestre como comunicado mesmo assim?",
  ip_purchase: "Compra", ip_sale: "Venda", ip_lease: "Arrendamento",
  ipm_value: "valor", ipm_payment: "meio de pagamento", ipm_artigo: "artigo matricial", ipm_party: "contraparte", ipm_name: "nome", ipm_tax: "NIF",
  ipm_id_type: "tipo de documento", ipm_id_number: "n.º do documento", ipm_nationality: "nacionalidade", ipm_address: "morada",
  kyc_h: "Identificação (branqueamento de capitais)", pe_id_type: "Documento de identificação", pe_pep: "Pessoa politicamente exposta", pe_kyc_date: "Data da identificação",
  pe_bo: "Beneficiário efetivo (empresas)", pe_funds: "Origem dos fundos", no: "Não",
  id_type_opts: ["Cartão de cidadão", "Passaporte", "Título de residência", "Bilhete de identidade estrangeiro", "Certidão comercial (empresa)"],
  funds_opts: ["Poupanças", "Crédito bancário", "Venda de outro imóvel", "Herança", "Rendimentos da atividade", "Capitais da empresa"],
  kyc_help: "Pedidos na compra e na venda e usados na comunicação ao IMPIC. PEP: pessoa politicamente exposta, ou familiar ou pessoa próxima de uma.",
  rentals: "Arrendamentos", rt_new: "Nova unidade", rt_edit: "Editar unidade", rt_search: "Procurar por imóvel, unidade, morada ou inquilino",
  rt_none: "Ainda não há unidades. Crie uma aqui ou dentro de um imóvel.", rt_none_match: "Nenhuma unidade corresponde à procura.",
  rt_help: "Cada imóvel arrendado tem as suas unidades: quartos, apartamentos, lugares de estacionamento, alojamento local. Rendas recebidas e despesas das unidades entram nas Contas do imóvel e nos Relatórios.",
  rt_receipt_help: "O recibo de renda eletrónico é emitido no Portal das Finanças. Aqui fica marcado se foi emitido.",
  rt_lease: "Contrato", rt_end: "Desativar a unidade", rt_reopen: "Reativar a unidade",
  rt_end_q: "Desativar esta unidade? Deixa de contar rendas a partir de agora. Os documentos ficam.",
  rt_q_expense_help: "Despesa da unidade: vai para a contabilidade e para as Contas do imóvel.", rt_q_doc_help: "Fica na pasta desta unidade.",
  rt_q_fee_help: "Recibo ou fatura emitido: receita ligada a esta unidade (a renda conta pelos meses marcados como pagos).",
  rt_late_count: "Unidades com atraso", rt_vacant: "Vaga", rt_vacant_n: "Unidades vagas", rt_no_property: "Sem imóvel", rt_new_here: "Unidade neste imóvel",
  rt_vacant_help: "Unidade vaga. Quando houver inquilino, registe o contrato.", rt_new_lease: "Novo contrato", rt_invoice: "Fatura", rt_receipt_doc: "Recibo emitido",
  rt_new_lease_q: "Terminar o contrato atual e registar um novo nesta unidade? O histórico do contrato atual fica guardado.",
  rt_addr_ph: "Vazio: a do imóvel", rt_form_help: "Sem inquilino e sem data de início, a unidade fica vaga. Quartos de estudante: um contrato por ano letivo, com novo contrato em cada mudança.",
  uk_all: "Todas as unidades", uk_unit: "Unidade", uk_kind: "Tipo", uk_name: "Nome da unidade", uk_name_ph: "Quarto 2, Lugar 14, 1.º Esq.",
  uk_room: "Quarto", uk_flat: "Apartamento", uk_house: "Moradia", uk_parking: "Estacionamento", uk_shop: "Loja", uk_storage: "Arrecadação", uk_al: "Alojamento local", uk_other: "Outra",
  al_short: "Alojamento local", al_unit: "Unidade", al_occ_short: "ocupação", al_siba_n: "{n} SIBA", al_net_year: "líquido no ano", al_siba_pending: "Hóspedes por comunicar (SIBA)",
  al_bookings: "Reservas", al_booking_new: "Nova reserva", al_booking_edit: "Editar reserva", al_guest: "Hóspede", al_dates: "Estadia", al_nights: "Noites",
  al_channel: "Canal", al_net: "Líquido", al_people: "pessoas", al_siba_mark: "Comunicado hoje", al_siba_late: "Atrasado", al_siba_todo: "Por comunicar",
  al_none: "Ainda sem reservas.", al_occupancy: "Ocupação {y}", al_nights_year: "Noites em {y}", al_gross: "Valor bruto", al_fees: "Comissões do canal", al_tax: "Taxa turística",
  al_help: "Os hóspedes estrangeiros comunicam-se no SIBA. O programa avisa quando passam {n} dias depois da entrada sem comunicação (prazo em Definições).",
  al_nat: "Nacionalidade", al_in: "Entrada", al_out: "Saída", al_siba_date: "Comunicado ao SIBA em", al_invoiced: "Fatura emitida", al_del_q: "Apagar esta reserva?",
  inv_set_title: "Mediadora e prazos", inv_set_med: "Trabalhamos com uma mediadora imobiliária",
  inv_set_med_help: "A mediadora é um papel, não uma parte do processo: mudar quem trata uma etapa não mexe em documentos, datas nem custos. Os documentos que ela entrega ficam no nosso arquivo.",
  inv_set_hand: "Quem trata cada etapa, por defeito", inv_set_hand_help: "Cada imóvel pode mudar isto na própria etapa. Diz a quem pedir o que falta.",
  inv_set_terms: "Prazos que o programa vigia", inv_set_imt: "Prazo de revenda do IMT (meses)", inv_set_siba: "Prazo SIBA (dias)", inv_set_impic: "Lembrar a comunicação trimestral ao IMPIC",
  inv_set_terms_help: "IMT: 12 meses desde a Lei 56/2023 (artigos 7.º e 11.º do CIMT). Confirme com o contabilista se a lei mudar. IMPIC: avisa enquanto o trimestre anterior não estiver marcado como comunicado.",
  err_al_dates: "A saída tem de ser depois da entrada", err_al_guest: "Falta o nome do hóspede", err_value: "Valor inválido",
  h_handler: "Quem trata a etapa", h_budget: "Orçamento", h_rental_started: "Unidade criada",
  tp_cmi_help: "",
});
Object.assign(T.en, {
  tab_procs: "Properties", processes: "Properties", proc_new: "New property", proc_old: "Organize an older property", proc_edit: "Edit property",
  board_search2: "Search reference, address, seller, buyer, article, year", closed_none: "No archived properties yet.", board_none: "No property found.",
  proc_old_help: "For a property that has moved on or finished: choose the stage it reached. Tasks of earlier stages are marked done.",
  prop_form_help: "With the tax article and the land registry number the program recognises this property's documents by itself. The reference and address name the folder.",
  biz_flip: "Buy to resell", biz_hold: "Buy to let", biz_card: "Kinds of deal and references", biz_add: "New kind of deal",
  biz_help: "Each kind has its own count, starting again every year: {x}. A new word only applies to new properties; references already given never change.",
  biz_add_help: "A new kind (Construction, Land...) has its own reference and follows the stages and documents of an existing kind.",
  co_h_ref: "Property references", co_ref_help: "Each new property gets the next reference, for example {x}. The count starts again every year.",
  role_owner: "Seller", role_buyer: "Buyer", role_tenant: "Tenant", role_mediator: "Mediator", role_architect: "Architect", role_contractor: "Contractor",
  prop_seller: "Seller (we buy from)", prop_owner_tax: "Seller tax number",
  tab_finance: "Accounts", handled_by: "Handled by", hand_company: "Us", hand_mediator: "Mediator", hand_both: "Us and the mediator",
  prov_label: "Handed over by", prov_from: "From: {p}", ask_to: "Ask: {p}",
  prov_company: "Us", prov_mediator: "Mediator", prov_seller: "Seller", prov_buyer: "Buyer", prov_architect: "Architect", prov_contractor: "Contractor",
  prov_camara: "Câmara", prov_notary: "Notary or solicitor", prov_bank: "Bank", prov_accountant: "Accountant", prov_other: "Other",
  req_btn: "Ask for documents", req_title: "Missing documents, by who has them",
  req_help: "Everything missing up to the next stage. Copy each list and send it; what arrives comes in through the program like any document.",
  req_intro: "To complete our file for this property, we need a copy of:", req_thanks: "Thank you.", req_expired: "expired",
  req_copy: "Copy the list", req_mail: "Send by e-mail", req_none: "Nothing is missing up to the next stage.",
  req_no_mediator: "Link the mediator to the property (People, role Mediator) to send the list by e-mail.", copied: "Copied",
  fin_invested: "Invested", fin_result: "Result", fin_margin_plan: "Expected margin", fin_roi: "Return", fin_days: "Days of capital",
  fin_sale: "Sale", fin_sale_target: "Expected sale", fin_rents: "Rents", fin_plan: "Deal analysis", fin_offer: "Asking price or offer",
  fin_buy_price: "Purchase price", fin_stamp: "Stamp duty (0.8 %)", fin_stamp_help: "estimate", fin_works_est: "Works estimate",
  fin_budget_total: "Cost budget", fin_plan_invest: "Expected investment", fin_target: "Expected sale price", fin_bought: "Bought for", fin_sold: "Sold for",
  fin_plan_help: "IMT is not in the estimate: it depends on the resale regime and the year's table. Record it as a cost when paid. With a budget per category, the expected investment uses the budget.",
  fin_budget: "Budget and real costs", fin_budgeted: "Budget", fin_spent: "Spent", fin_left: "Left", fin_budget_save: "Save budget",
  fin_budget_help: "Type the budget of each category and save. Spending comes from the invoices and expenses linked to this property and its units.",
  fin_rent_received: "Rent received", fin_al_net: "Local lodging (net)", fin_other_in: "Other income", fin_costs: "Costs", fin_unit: "Unit",
  fin_vat_help: "Amounts include VAT: on the sale of a used home (VAT exempt) the company usually cannot recover it. Check the treatment with the accountant.",
  fin_resale_until: "IMT resale regime: sell by {d} ({n} days). {m} months from the purchase deed.",
  fin_resale_met: "IMT resale regime: sold in time ({d}).", fin_resale_lost: "IMT resale regime: the term ({d}) has passed. Talk to the accountant.",
  deal_h: "Purchase and sale", deal_buy: "Purchase", deal_sale: "Sale", deal_cpcv: "CPCV date", deal_deed: "Deed date", deal_payment: "Means of payment",
  deal_imt: "IMT", deal_loan: "Bank financing", deal_sale_price: "Sale price",
  deal_help: "These figures and dates feed the Accounts, the IMT term and the IMPIC report.",
  imt_none: "-", imt_exempt: "Exempt at purchase (habitual reseller)", imt_refund: "Paid, refunded after resale", imt_paid: "Paid, no resale regime",
  pay_transfer: "Bank transfer", pay_cheque: "Cheque", pay_loan: "Bank loan", pay_mixed: "Mixed", pay_other: "Other",
  units: "Units", units_none: "No units yet. A room, a flat, a parking space or a local lodging.", rt_new_unit: "Unit",
  al_resale: "IMT resale term", al_siba: "SIBA not reported: {g}", al_impic: "Quarterly IMPIC report",
  ip_title: "IMPIC: quarterly report", ip_excel: "Data in Excel", ip_mark: "Mark as reported", ip_unmark: "Unmark", ip_count: "Deals",
  ip_missing: "Missing data", ip_state: "Status", ip_sent_on: "Reported on {d}", ip_to_send: "To report", ip_nothing: "Nothing to report",
  ip_kind: "Deal", ip_party: "Counterparty", ip_value: "Value", ip_complete: "Complete",
  ip_none: "No purchases, sales or leases of 2,500 € or more in this quarter.",
  ip_help: "Purchases and sales by deed date; leases with a monthly rent of 2,500 € or more by start date. The Excel gathers the data to fill in the report on the IMPIC portal; check every field against the official form.",
  ip_mark_q: "Some data is still missing. Mark the quarter as reported anyway?",
  ip_purchase: "Purchase", ip_sale: "Sale", ip_lease: "Lease",
  ipm_value: "value", ipm_payment: "means of payment", ipm_artigo: "tax article", ipm_party: "counterparty", ipm_name: "name", ipm_tax: "tax number",
  ipm_id_type: "kind of document", ipm_id_number: "document number", ipm_nationality: "nationality", ipm_address: "address",
  kyc_h: "Identification (anti-money laundering)", pe_id_type: "Identity document", pe_pep: "Politically exposed person", pe_kyc_date: "Identified on",
  pe_bo: "Beneficial owner (companies)", pe_funds: "Source of funds", no: "No",
  id_type_opts: ["Citizen card", "Passport", "Residence permit", "Foreign identity card", "Company registry certificate"],
  funds_opts: ["Savings", "Bank loan", "Sale of another property", "Inheritance", "Business income", "Company funds"],
  kyc_help: "Asked at purchase and sale, and used in the IMPIC report. PEP: politically exposed person, or a relative or close associate of one.",
  rentals: "Lettings", rt_new: "New unit", rt_edit: "Edit unit", rt_search: "Search property, unit, address or tenant",
  rt_none: "No units yet. Create one here or inside a property.", rt_none_match: "No unit matches the search.",
  rt_help: "Each let property has its units: rooms, flats, parking spaces, local lodging. Rent received and unit costs count in the property's Accounts and in Reports.",
  rt_receipt_help: "The electronic rent receipt is issued on the Portal das Finanças. Here it is only marked as issued.",
  rt_lease: "Lease", rt_end: "Deactivate the unit", rt_reopen: "Reactivate the unit",
  rt_end_q: "Deactivate this unit? Rent stops counting from now. Documents stay.",
  rt_q_expense_help: "A cost of the unit: it goes to the accountant and to the property's Accounts.", rt_q_doc_help: "Kept in this unit's folder.",
  rt_q_fee_help: "Receipt or invoice issued: income linked to this unit (rent counts from the months marked paid).",
  rt_late_count: "Units in arrears", rt_vacant: "Vacant", rt_vacant_n: "Vacant units", rt_no_property: "No property", rt_new_here: "Unit in this property",
  rt_vacant_help: "Vacant unit. When there is a tenant, record the lease.", rt_new_lease: "New lease", rt_invoice: "Invoice", rt_receipt_doc: "Receipt issued",
  rt_new_lease_q: "End the current lease and record a new one in this unit? The current lease history is kept.",
  rt_addr_ph: "Empty: the property's", rt_form_help: "With no tenant and no start date the unit is vacant. Student rooms: one lease per academic year, a new lease at each change.",
  uk_all: "All units", uk_unit: "Unit", uk_kind: "Kind", uk_name: "Unit name", uk_name_ph: "Room 2, Space 14, 1st left",
  uk_room: "Room", uk_flat: "Flat", uk_house: "House", uk_parking: "Parking", uk_shop: "Shop", uk_storage: "Storage", uk_al: "Local lodging", uk_other: "Other",
  al_short: "Local lodging", al_unit: "Unit", al_occ_short: "occupied", al_siba_n: "{n} SIBA", al_net_year: "net this year", al_siba_pending: "Guests to report (SIBA)",
  al_bookings: "Bookings", al_booking_new: "New booking", al_booking_edit: "Edit booking", al_guest: "Guest", al_dates: "Stay", al_nights: "Nights",
  al_channel: "Channel", al_net: "Net", al_people: "people", al_siba_mark: "Reported today", al_siba_late: "Late", al_siba_todo: "To report",
  al_none: "No bookings yet.", al_occupancy: "Occupancy {y}", al_nights_year: "Nights in {y}", al_gross: "Gross", al_fees: "Channel fees", al_tax: "Tourist tax",
  al_help: "Foreign guests are reported on SIBA. The program warns when {n} days pass after check-in with no report (term in Settings).",
  al_nat: "Nationality", al_in: "Check-in", al_out: "Check-out", al_siba_date: "Reported to SIBA on", al_invoiced: "Invoice issued", al_del_q: "Delete this booking?",
  inv_set_title: "Mediator and terms", inv_set_med: "We work with a real estate mediator",
  inv_set_med_help: "The mediator is a role, not part of the process: changing who handles a stage moves no document, date or cost. What the mediator hands over is kept in our archive.",
  inv_set_hand: "Who handles each stage, by default", inv_set_hand_help: "Each property can change this in the stage itself. It says who to ask for what is missing.",
  inv_set_terms: "Terms the program watches", inv_set_imt: "IMT resale term (months)", inv_set_siba: "SIBA term (days)", inv_set_impic: "Remind the quarterly IMPIC report",
  inv_set_terms_help: "IMT: 12 months since Lei 56/2023 (CIMT articles 7 and 11). Check with the accountant if the law changes.",
  err_al_dates: "Check-out must be after check-in", err_al_guest: "The guest's name is missing", err_value: "Invalid value",
  h_handler: "Who handles the stage", h_budget: "Budget", h_rental_started: "Unit created",
  tp_cmi_help: "",
});
Object.assign(T.pt, {fin_offer: "Preço pedido", deal_loan: "Financiamento", fin_target: "Venda prevista", deal_sale_price: "Preço de venda", fin_buy_price: "Preço de compra",
  imt_exempt: "Isento (revenda)", imt_refund: "Pago, a recuperar", imt_paid: "Pago",
  pay_transfer: "Transferência", pay_cheque: "Cheque", pay_loan: "Crédito", pay_mixed: "Misto", pay_other: "Outro",
  pe_id_number: "N.º do documento", pe_id_type: "Tipo de documento", pe_pep: "Exposta politicamente", pe_bo: "Beneficiário efetivo"});
Object.assign(T.en, {fin_offer: "Asking price", deal_loan: "Financing", fin_target: "Expected sale", deal_sale_price: "Sale price",
  imt_exempt: "Exempt (resale)", imt_refund: "Paid, to recover", imt_paid: "Paid",
  pay_transfer: "Transfer", pay_cheque: "Cheque", pay_loan: "Loan", pay_mixed: "Mixed", pay_other: "Other",
  pe_id_number: "Document number", pe_id_type: "Kind of document", pe_pep: "Politically exposed", pe_bo: "Beneficial owner"});
Object.assign(T.pt, {inv_set_imt: "Revenda IMT (meses)", inv_set_impic: "Lembrar o IMPIC", pe_pep: "PEP", inv_set_siba: "Prazo SIBA (dias)"});
Object.assign(T.en, {inv_set_imt: "IMT resale (months)", inv_set_impic: "Remind IMPIC", pe_pep: "PEP"});
Object.assign(T.pt, {inv_set_imt: "Prazo de revenda IMT (meses)", inv_set_impic: "Lembrar a comunicação trimestral ao IMPIC"});
Object.assign(T.en, {inv_set_imt: "IMT resale term (months)", inv_set_impic: "Remind the quarterly IMPIC report"});
Object.assign(T.pt, {fin_imt_back: "IMT a pedir de volta depois da venda dentro do prazo: {v}. Não está descontado no resultado; conta quando for devolvido."});
Object.assign(T.en, {fin_imt_back: "IMT to claim back after a sale within the term: {v}. Not deducted from the result; it counts when refunded."});
Object.assign(T.pt, {ag_lease: "Contrato de arrendamento", ag_works: "Contrato com empreiteiro", ag_write_lease: "Escrever contrato",
  ag_kind_lease: "Arrendamentos", ag_kind_works: "Empreitadas", ag_kind_services: "Prestações de serviços",
  ag_where: "Processo e unidade", uk_unit: "Unidade", ag_pick_person: "Escolher das Pessoas", ag_plan_desc: "Quando se paga", ag_plan_add: "Prestação",
  ag_clauses: "Cláusulas", ag_new_clause: "Nova cláusula", ag_from_lib: "Da biblioteca", ag_reset: "Repor as cláusulas de origem",
  ag_reset_q: "Repor as cláusulas de origem? As alterações e as cláusulas novas deste contrato perdem-se.", ag_reset_hint: "As cláusulas foram alteradas à mão e ficaram como estão. Use \"Repor as cláusulas de origem\" para as ajustar ao novo tipo.",
  ag_up: "Subir", ag_down: "Descer", ag_close: "Fechar", ag_untitled: "(sem título)", ag_cl_title: "Título da cláusula",
  ag_to_lib: "Guardar na biblioteca", ag_markers: "Use {rent}, {start}, {t_name}... para valores do formulário e {c:caucao} para o número de outra cláusula.",
  ag_del_q: "Apagar esta cláusula deste contrato?", ag_lib_need: "A cláusula precisa de título e texto.", ag_lib_saved: "Cláusula guardada na biblioteca",
  ag_lib_n: "{n} cláusula(s) na biblioteca.", ag_lib_manage: "Gerir", ag_lib_title: "Biblioteca de cláusulas", ag_lib_empty: "A biblioteca está vazia.",
  ag_blank_n: "{n} espaço(s) em branco", ag_blank_q: "Há {n} espaço(s) em branco. Saem como linha para preencher à mão. Gerar mesmo assim?",
  ag_ref_missing: "Uma cláusula remete para outra que foi desligada ou apagada ({c}). Aparece \"?\" no texto.",
  ag_dup: "Usar como base", ag_dup_help: "Abre um contrato novo com os dados e as cláusulas deste",
  ag_help_lease: "Escolha o tipo de imóvel e a finalidade: as cláusulas ajustam-se (quarto, lugar de estacionamento, habitação, comércio). Pode desligar, editar, mover e acrescentar cláusulas. O Word fica numerado e arquivado na unidade ou no processo. Depois de assinado, comunique o contrato às Finanças (Modelo 2) até ao fim do mês seguinte ao início.",
  ag_help_works: "Empreitada para obras; prestação de serviços para trabalhos sem obra (limpeza, projeto, fiscalização). Pode desligar, editar, mover e acrescentar cláusulas. O Word fica numerado e arquivado no processo.",
  w_parking_purpose: "Um lugar de estacionamento é arrendamento não habitacional: a finalidade foi mudada para fins não habitacionais.",
  w_min_year: "Habitação permanente: a lei fixa o prazo mínimo de 1 ano (art. 1095.º CC). Um prazo menor passa a 1 ano.",
  w_renew_3: "Renovação por menos de 3 anos na habitação permanente: os tribunais dividem-se sobre se é válida (art. 1096.º CC). Confirme com o jurista.",
  w_deposit_2: "A caução passa de 2 rendas, o máximo do art. 1076.º CC.", w_advance_2: "Mais de 2 rendas adiantadas, o máximo do art. 1076.º CC.",
  w_licence: "Falta a licença de utilização ou o certificado energético. São obrigatórios para arrendar habitação.",
  w_motive: "Habitação não permanente: indique o motivo (estudo, trabalho temporário), senão o contrato pode valer como habitação permanente.",
  w_alvara: "Obra acima de 20.000 €: o empreiteiro tem de ter alvará ou certificado do IMPIC e o número deve constar do contrato (art. 26.º Lei 41/2015).",
  w_art26: "Obra acima de 20.000 €: o contrato tem de ser escrito e indicar a obra e o prazo de execução (art. 26.º Lei 41/2015).",
  w_reverse: "Autoliquidação de IVA: desde 1 de julho de 2026 só se aplica se o empreiteiro tiver alvará ou certificado IMPIC e a empresa for sujeito passivo com direito a dedução. Confirme com o contabilista.",
  w_plan_100: "As percentagens do plano de pagamentos não somam 100 %.",
  err_lease_al: "Alojamento local não é arrendamento. Use o registo de reservas da unidade."});
Object.assign(T.en, {ag_lease: "Lease contract", ag_works: "Contractor agreement", ag_write_lease: "Write contract",
  ag_kind_lease: "Leases", ag_kind_works: "Works contracts", ag_kind_services: "Service contracts",
  ag_where: "Process and unit", uk_unit: "Unit", ag_pick_person: "Pick from People", ag_plan_desc: "When it is paid", ag_plan_add: "Instalment",
  ag_clauses: "Clauses", ag_new_clause: "New clause", ag_from_lib: "From the library", ag_reset: "Restore the original clauses",
  ag_reset_q: "Restore the original clauses? This contract's changes and new clauses are lost.", ag_reset_hint: "The clauses were changed by hand and stay as they are. Use \"Restore the original clauses\" to match the new kind.",
  ag_up: "Up", ag_down: "Down", ag_close: "Close", ag_untitled: "(no title)", ag_cl_title: "Clause title",
  ag_to_lib: "Save to library", ag_markers: "Use {rent}, {start}, {t_name}... for form values and {c:caucao} for another clause's number.",
  ag_del_q: "Delete this clause from this contract?", ag_lib_need: "The clause needs a title and text.", ag_lib_saved: "Clause saved to the library",
  ag_lib_n: "{n} clause(s) in the library.", ag_lib_manage: "Manage", ag_lib_title: "Clause library", ag_lib_empty: "The library is empty.",
  ag_blank_n: "{n} blank(s)", ag_blank_q: "There are {n} blank(s). They print as a line to fill in by hand. Make it anyway?",
  ag_ref_missing: "A clause points to another that was switched off or deleted ({c}). It shows \"?\" in the text.",
  ag_dup: "Use as base", ag_dup_help: "Opens a new contract with this one's data and clauses",
  ag_help_lease: "Pick the kind of property and the use: the clauses adjust (room, parking space, home, business). You can switch off, edit, move and add clauses. The Word file is numbered and filed in the unit or the process. Once signed, report the lease to the tax office (Modelo 2) by the end of the month after it starts.",
  ag_help_works: "Works contract for building work; service contract for jobs that are not building work (cleaning, design, supervision). You can switch off, edit, move and add clauses. The Word file is numbered and filed in the process.",
  w_parking_purpose: "A parking space is a non-residential lease: the use was changed to non-residential.",
  w_min_year: "Permanent home: the law sets a 1 year minimum (CC art. 1095). A shorter term becomes 1 year.",
  w_renew_3: "Renewal under 3 years for a permanent home: courts are split on whether it is valid (CC art. 1096). Check with the lawyer.",
  w_deposit_2: "The deposit is above 2 rents, the maximum in CC art. 1076.", w_advance_2: "More than 2 rents in advance, the maximum in CC art. 1076.",
  w_licence: "The use licence or energy certificate is missing. Both are required to let a home.",
  w_motive: "Non-permanent home: give the reason (study, temporary work), or the lease may count as a permanent home.",
  w_alvara: "Works above 20,000 €: the contractor needs an IMPIC licence or certificate and its number must be in the contract (Lei 41/2015 art. 26).",
  w_art26: "Works above 20,000 €: the contract must be written and state the works and the completion date (Lei 41/2015 art. 26).",
  w_reverse: "VAT reverse charge: since 1 July 2026 it applies only if the contractor holds an IMPIC licence or certificate and the company can deduct VAT. Check with the accountant.",
  w_plan_100: "The payment plan percentages do not add up to 100 %.",
  err_lease_al: "Short-term letting is not a lease. Use the unit's booking log."});
Object.assign(T.pt, {ag_edit: "Editar"}); Object.assign(T.en, {ag_edit: "Edit"});
Object.assign(T.pt, {ag_write: "Escrever contrato", ag_cpcv: "Contrato-promessa (CPCV)",
  agk_lease: "Arrendamento", agk_lease_h: "Quarto, casa, apartamento, lugar de estacionamento, loja", agk_end: "Revogação do arrendamento",
  agk_end_h: "Fim por acordo, entrega das chaves e caução (art. 1082.º CC)", agk_cpcv_buy: "CPCV de compra", agk_cpcv_buy_h: "A empresa promete comprar, com sinal",
  agk_cpcv_sell: "CPCV de venda", agk_cpcv_sell_h: "A empresa promete vender, com sinal", agk_works: "Empreitada", agk_works_h: "Obras com empreiteiro",
  agk_services: "Prestação de serviços", agk_services_h: "Trabalhos que não são obra (limpeza, projeto, fiscalização)",
  ag_pick_help: "Dentro de um processo ou de uma unidade, o contrato já vem preenchido com o imóvel e as pessoas.",
  ag_kind_end: "Revogações", ag_kind_cpcv_buy: "CPCV de compra", ag_kind_cpcv_sell: "CPCV de venda",
  ag_help_cpcv: "Escolha se a empresa compra ou vende: as partes trocam de lugar e as cláusulas ajustam-se (crédito bancário, visitas técnicas, mediadora, cessão da posição). As assinaturas têm de ser reconhecidas presencialmente.",
  ag_help_end: "Acordo para terminar um arrendamento antes do prazo ou na data combinada: entrega das chaves, rendas em dívida e devolução da caução. Depois, comunique o fim do contrato às Finanças.",
  w_cpcv_licence: "Falta a licença de utilização. Sem ela o notário não certifica o CPCV (art. 410.º, n.º 3 CC).",
  w_cpcv_410: "As assinaturas do CPCV têm de ser reconhecidas presencialmente por notário, advogado ou solicitador (art. 410.º, n.º 3 CC).",
  w_cpcv_over: "O sinal e o reforço passam o preço.", w_cpcv_spouse: "O vendedor é casado: confirme o regime de bens e se o cônjuge também tem de assinar.",
  w_end_back: "A caução a devolver é maior do que a caução recebida."});
Object.assign(T.en, {ag_write: "Write contract", ag_cpcv: "Promissory contract (CPCV)",
  agk_lease: "Lease", agk_lease_h: "Room, house, flat, parking space, shop", agk_end: "Lease termination",
  agk_end_h: "End by agreement, keys and deposit (CC art. 1082)", agk_cpcv_buy: "Purchase CPCV", agk_cpcv_buy_h: "The company promises to buy, with a deposit",
  agk_cpcv_sell: "Sale CPCV", agk_cpcv_sell_h: "The company promises to sell, with a deposit", agk_works: "Works contract", agk_works_h: "Building works with a contractor",
  agk_services: "Service contract", agk_services_h: "Jobs that are not building work (cleaning, design, supervision)",
  ag_pick_help: "Inside a process or a unit, the contract comes filled with the property and the people.",
  ag_kind_end: "Terminations", ag_kind_cpcv_buy: "Purchase CPCV", ag_kind_cpcv_sell: "Sale CPCV",
  ag_help_cpcv: "Choose whether the company buys or sells: the parties swap places and the clauses adjust (bank loan, technical visits, estate agency, assignment). Signatures must be certified in person.",
  ag_help_end: "Agreement to end a lease early or on an agreed date: keys, unpaid rent and deposit refund. Then report the end of the lease to the tax office.",
  w_cpcv_licence: "The use licence is missing. Without it the notary will not certify the CPCV (CC art. 410(3)).",
  w_cpcv_410: "CPCV signatures must be certified in person by a notary, lawyer or solicitor (CC art. 410(3)).",
  w_cpcv_over: "Deposit and extra deposit are above the price.", w_cpcv_spouse: "The seller is married: check the property regime and whether the spouse must also sign.",
  w_end_back: "The deposit to return is more than the deposit received."});

// import from Invoice Archive on another computer
Object.assign(T.pt, {ia_import: "Importar do Invoice Archive", ia_here: "Deste computador", ia_here_h: "O Invoice Archive instalado aqui: {n} faturas, com os dados de cada uma.",
  ia_folder: "De uma pasta", ia_folder_h: "A pasta Invoice Archive copiada do outro computador (pen, disco externo, pasta partilhada).",
  ia_zip: "De um zip", ia_zip_h: "Um zip da pasta Invoice Archive do outro computador.",
  ia_other_help: "No outro computador, a pasta chama-se Invoice Archive e está em Documentos. Copie a pasta inteira, com a subpasta _archive, para trazer também as datas, os números, os totais e as categorias. Uma pasta só com PDFs também serve: os ficheiros vão para Por identificar para serem lidos.",
  ia_nothing: "Nessa pasta não há faturas nem dados do Invoice Archive.", ia_loose_q: "Esta pasta não tem os dados do Invoice Archive, só ficheiros. Pôr os {n} ficheiros em Por identificar para serem lidos e arquivados?",
  ia_loose_done: "{n} ficheiros em Por identificar.", err_ia_read: "Não foi possível ler essa pasta ou esse zip.", ia_importing: "A importar {a} de {b}..."});
Object.assign(T.en, {ia_import: "Import from Invoice Archive", ia_here: "From this computer", ia_here_h: "The Invoice Archive installed here: {n} invoices, with the data of each one.",
  ia_folder: "From a folder", ia_folder_h: "The Invoice Archive folder copied from the other computer (USB stick, external drive, shared folder).",
  ia_zip: "From a zip", ia_zip_h: "A zip of the Invoice Archive folder of the other computer.",
  ia_other_help: "On the other computer the folder is called Invoice Archive and sits in Documents. Copy the whole folder, with its _archive subfolder, to bring the dates, numbers, totals and categories too. A folder with only PDFs works as well: the files go to the inbox to be read.",
  ia_nothing: "That folder has no invoices and no Invoice Archive data.", ia_loose_q: "This folder has no Invoice Archive data, only files. Put the {n} files in the inbox to be read and filed?",
  ia_loose_done: "{n} files in the inbox.", err_ia_read: "That folder or zip could not be read.", ia_importing: "Importing {a} of {b}..."});
// V1.4: Arquivo, search from any screen
Object.assign(T.pt, {tab_procs: "Imóveis", tab_files: "Arquivo", tab_inbox2: "Entrada", gs_ph: "Procurar...", gs_procs: "Processos", gs_docs: "Documentos e faturas",
  gs_none: "Nada encontrado.", ct_upload: "Juntar contrato recebido", ag_lib_help: "Cláusulas da empresa, para juntar a qualquer contrato escrito pelo programa (Da biblioteca). Também se guardam a partir do próprio contrato.",
  ag_lib_kind: "Para", ag_lib_text: "Texto da cláusula", ag_lib_del_q: "Apagar esta cláusula da biblioteca? Os contratos já feitos não mudam.",
  ag_libk_lease: "Arrendamento", ag_libk_end: "Revogação do arrendamento", ag_libk_cpcv: "CPCV", ag_libk_works: "Empreitada e prestação de serviços"});
Object.assign(T.en, {tab_procs: "Properties", tab_files: "Archive", tab_inbox2: "Inbox", gs_ph: "Search...", gs_procs: "Processes", gs_docs: "Documents and invoices",
  gs_none: "Nothing found.", ct_upload: "Add a received contract", ag_lib_help: "The company's clauses, to add to any contract the program writes (From the library). They can also be saved from the contract itself.",
  ag_lib_kind: "For", ag_lib_text: "Clause text", ag_lib_del_q: "Delete this clause from the library? Contracts already made do not change.",
  ag_libk_lease: "Lease", ag_libk_end: "Lease termination", ag_libk_cpcv: "CPCV", ag_libk_works: "Works and service contracts"});
Object.assign(T.pt, {cp_none: "Ainda não há contratos. Use + Escrever contrato, ou escreva-o dentro do processo, no separador Contratos."});
Object.assign(T.en, {cp_none: "No contracts yet. Use + Write contract, or write it inside the process, in its Contracts tab."});
Object.assign(T.pt, {ct_received: "Recebidos e arquivados"}); Object.assign(T.en, {ct_received: "Received and filed"});
Object.assign(T.pt, {stab_company: "Empresa", stab_procs: "Processos", stab_files: "Arquivo e nomes", stab_contracts: "Contratos e modelos", stab_program: "Programa"});
Object.assign(T.en, {stab_company: "Company", stab_procs: "Processes", stab_files: "Archive and names", stab_contracts: "Contracts and models", stab_program: "Program"});
Object.assign(T.pt, {set_custom_help: "Crie-os em Arquivo > Entrada: escreva o nome e escolha \"Guardar como novo tipo\"."});
Object.assign(T.en, {set_custom_help: "Make them in Archive > Inbox: type the name and choose \"Save as a new kind\"."});
// V1.5: invoices asked for by the accountant
Object.assign(T.pt, {inv_any_year: "Todos os anos", inv_search2: "Procurar: fornecedor, NIF, número, valor, categoria...", inv_picked_n: "{n} fatura(s) marcada(s)",
  inv_show_picked: "Ver só as marcadas", inv_show_all: "Ver a pesquisa", inv_zip: "Zip para o contabilista", inv_clear: "Limpar marcas", inv_pick_all: "Marcar todas as da lista",
  inv_pick_help: "Marque as faturas que o contabilista pediu. As marcas ficam guardadas enquanto procura outras, muda de separador ou fecha o programa.",
  req_open: "Lista do contabilista", inv_clear_q: "Tirar a marca a todas as faturas marcadas?", inv_zip_done: "Zip pronto", inv_zip_n: "{n} fatura(s) no zip, com a lista em Excel.",
  inv_zip_nofile: "{n} sem ficheiro no arquivo", req_reply_done: "A lista do contabilista vai também no zip, colorida: verde enviada (com o nome do ficheiro), vermelho em falta. Fica uma cópia na mesma pasta.",
  req_still_missing: "{n} fatura(s) continuam em falta: estão na lista colorida e no e-mail.", inv_mail: "Escrever e-mail ao contabilista",
  inv_mail_help: "O e-mail abre já escrito. Junte o zip a partir da pasta que se abre com Abrir a pasta.", inv_mail_subject: "Faturas pedidas",
  inv_mail_body: "Bom dia,\n\nSeguem em anexo as {n} faturas pedidas, com a lista.\n\nCumprimentos", req_mail_missing: "Ainda em falta:",
  req_title: "Lista do contabilista", req_help: "Excel (também uma Google Sheet descarregada como Excel ou CSV), CSV, ou linhas coladas do e-mail. Pode ter qualquer formato: o programa encontra as colunas de data, fornecedor, NIF, número e valor. As faturas encontradas ficam marcadas.",
  req_drop: "Largue aqui o ficheiro da lista, ou clique para o escolher", req_paste: "Ou cole a lista aqui (uma fatura por linha)", req_paste_ph: "Galp FT 2025/1234 60,00 14/03/2025\nRestaurante O Forno 38,50 02/02/2026",
  req_check: "Verificar", req_nothing: "Escolha um ficheiro ou cole a lista.", req_result: "Resultado da lista", req_summary: "{t} faturas na lista: {f} encontradas e marcadas, {m} em falta.",
  req_sk_sent: "{n} já tinham sido enviadas (estavam a verde com o estado Enviada).", req_sk_done: "{n} estavam marcadas como resolvidas pelo contabilista (a verde) e ficaram de fora.",
  req_found: "Encontradas", req_check_me: "confirme", req_missing: "Em falta", req_after: "Pode procurar e marcar mais faturas antes de fazer o zip. As em falta: peça uma cópia ao fornecedor (Copiar lista em falta).",
  req_zip: "Fazer o zip e devolver a lista colorida", req_copy: "Copiar lista em falta",
  err_list_xls: "Este Excel é do formato antigo (.xls). Abra-o e guarde como .xlsx, ou instale o programa completo desta versão.", err_list_format: "Guarde a lista como Excel (.xlsx) ou CSV e tente de novo.",
  err_list_empty: "Não foi encontrada nenhuma fatura nessa lista.", err_list_gone: "A lista já não está em memória: verifique-a de novo.", err_list_read: "Não foi possível ler essa lista."});
Object.assign(T.en, {inv_any_year: "All years", inv_search2: "Search: supplier, tax number, number, amount, category...", inv_picked_n: "{n} invoice(s) ticked",
  inv_show_picked: "Show only the ticked ones", inv_show_all: "Back to the search", inv_zip: "Zip for the accountant", inv_clear: "Clear ticks", inv_pick_all: "Tick every invoice in the list",
  inv_pick_help: "Tick the invoices the accountant asked for. The ticks stay while you search for others, change tab or close the program.",
  req_open: "Accountant's list", inv_clear_q: "Untick all ticked invoices?", inv_zip_done: "Zip ready", inv_zip_n: "{n} invoice(s) in the zip, with the Excel list.",
  inv_zip_nofile: "{n} have no file in the archive", req_reply_done: "The accountant's list is in the zip too, coloured: green sent (with the file name), red missing. A copy stays in the same folder.",
  req_still_missing: "{n} invoice(s) are still missing: they are in the coloured list and the e-mail.", inv_mail: "Write the e-mail to the accountant",
  inv_mail_help: "The e-mail opens already written. Attach the zip from the folder that Open folder shows.", inv_mail_subject: "Requested invoices",
  inv_mail_body: "Hello,\n\nPlease find attached the {n} invoices you asked for, with the list.\n\nBest regards", req_mail_missing: "Still missing:",
  req_title: "Accountant's list", req_help: "Excel (also a Google Sheet downloaded as Excel or CSV), CSV, or lines pasted from the e-mail. Any layout: the program finds the date, supplier, tax number, number and amount columns. Invoices found get ticked.",
  req_drop: "Drop the list file here, or click to choose it", req_paste: "Or paste the list here (one invoice per line)", req_paste_ph: "Galp FT 2025/1234 60.00 14/03/2025\nO Forno restaurant 38.50 02/02/2026",
  req_check: "Check", req_nothing: "Choose a file or paste the list.", req_result: "Result of the list", req_summary: "{t} invoices in the list: {f} found and ticked, {m} missing.",
  req_sk_sent: "{n} had already been sent (green with the status Sent).", req_sk_done: "{n} were marked as resolved by the accountant (green) and were left out.",
  req_found: "Found", req_check_me: "check", req_missing: "Missing", req_after: "You can search and tick more invoices before making the zip. For the missing ones, ask the supplier for a copy (Copy missing list).",
  req_zip: "Make the zip and send the list back coloured", req_copy: "Copy missing list",
  err_list_xls: "This Excel is the old format (.xls). Open it and save as .xlsx, or install the full program of this version.", err_list_format: "Save the list as Excel (.xlsx) or CSV and try again.",
  err_list_empty: "No invoice was found in that list.", err_list_gone: "The list is no longer in memory: check it again.", err_list_read: "That list could not be read."});
Object.assign(T.pt, {bu_many: "Criar várias", bu_title: "Criar várias unidades", bu_name: "Nome", bu_name_def: "Lugar", bu_name_room: "Quarto", bu_name_storage: "Arrecadação",
  bu_from: "Do número", bu_to: "Ao número", bu_rent: "Renda habitual", bu_make: "Criar", bu_example: "{a} a {b}: {n} unidades, todas livres.", bu_done: "{n} unidades criadas.",
  bu_skipped: "{n} já existiam e ficaram como estavam.",
  ul_title: "Registo próprio desta unidade (opcional)", ul_fracao: "Fração", ul_artigo: "Artigo matricial", ul_desc: "Descrição predial", ul_lic: "Licença de utilização",
  ul_help: "Quando a unidade é uma fração com registo próprio (um lugar de estacionamento, um apartamento), o contrato de arrendamento usa estes dados em vez dos do imóvel."});
Object.assign(T.en, {bu_many: "Create many", bu_title: "Create many units", bu_name: "Name", bu_name_def: "Space", bu_name_room: "Room", bu_name_storage: "Storage",
  bu_from: "From number", bu_to: "To number", bu_rent: "Usual rent", bu_make: "Create", bu_example: "{a} to {b}: {n} units, all vacant.", bu_done: "{n} units created.",
  bu_skipped: "{n} already existed and were left as they were.",
  ul_title: "This unit's own registry data (optional)", ul_fracao: "Unit letter (fração)", ul_artigo: "Tax article", ul_desc: "Land registry number", ul_lic: "Use licence",
  ul_help: "When the unit is a fração with its own registry (a parking space, a flat), the lease uses these instead of the property's."});
Object.assign(T.pt, {q_same_sel: "Selecionar todas", q_all_fields: "Todos os campos (duplo clique)"});
Object.assign(T.en, {q_same_sel: "Select them all", q_all_fields: "All fields (double click)"});
Object.assign(T.pt, {q_all_fields: "Todos os campos"}); Object.assign(T.en, {q_all_fields: "All fields"});
Object.assign(T.pt, {zoom_fit: "Página inteira"}); Object.assign(T.en, {zoom_fit: "Whole page"});
Object.assign(T.pt, {tab_parties: "Fornecedores", pa_search: "Procurar fornecedor ou cliente, NIF...", pa_name: "Nome", pa_legal: "Nome legal", pa_last: "Última fatura",
  pa_also: "Também escrito como", pa_see: "Ver faturas", pa_none: "Ainda não há fornecedores nem clientes.", pa_edit: "Fornecedor ou cliente",
  pa_apply: "Mudar também nas {n} faturas já arquivadas", pa_apply_help: "O nome e o NIF mudam no programa, nas pesquisas e nas listas para o contabilista. Os nomes dos ficheiros já arquivados ficam como estão.",
  pa_saved_n: "Guardado. {n} faturas atualizadas.", pa_help: "Os fornecedores e clientes vêm das faturas arquivadas. O nome daqui é o que o programa usa nas faturas novas do mesmo NIF. Mudar o NIF para o de outro fornecedor junta os dois.",
  err_party: "Escreva o nome.", err_tax: "Esse NIF não é válido."});
Object.assign(T.en, {tab_parties: "Suppliers", pa_search: "Search supplier or client, tax number...", pa_name: "Name", pa_legal: "Legal name", pa_last: "Last invoice",
  pa_also: "Also written as", pa_see: "See invoices", pa_none: "No suppliers or clients yet.", pa_edit: "Supplier or client",
  pa_apply: "Change it also in the {n} invoices already filed", pa_apply_help: "Name and tax number change in the program, in searches and in the accountant's lists. The file names of invoices already filed stay as they are.",
  pa_saved_n: "Saved. {n} invoices updated.", pa_help: "Suppliers and clients come from the filed invoices. The name here is the one the program uses for new invoices with the same tax number. Changing the tax number to another supplier's joins the two.",
  err_party: "Type the name.", err_tax: "That tax number is not valid."});
Object.assign(T.pt, {q_various: "(vários)", q_many_help: "O que escrever aqui vale para todas as selecionadas. Um campo vazio não muda nada. O número e o total de cada uma ficam como estão: abra uma de cada vez para os mudar."});
Object.assign(T.en, {q_various: "(various)", q_many_help: "What you type here goes to all the selected ones. An empty field changes nothing. Each one's number and total stay: open them one by one to change those."});
/* V1.5.4: Faturas */
Object.assign(T.pt, {
  inv_excel: "Excel", inv_cat_all: "Todas as categorias", inv_chk_all: "Por verificar: nada", inv_chk_noamt: "Sem valor",
  inv_chk_notax: "Sem NIF", inv_chk_nonum: "Sem número", inv_chk_unpaid: "Por pagar", inv_chk_dup: "Repetidas",
  inv_bulk: "Alterar as escolhidas", inv_noamt_note: "{n} fatura(s) sem valor não entram nos totais.", inv_see: "Ver",
  inv_no_nif: "sem NIF", inv_dup_mark: "repetida?", inv_paid_toggle: "Clique para marcar como pago ou por pagar",
  inv_more: "Mostrar mais ({n} por mostrar)", inv_none_filter: "Nenhuma fatura com este filtro neste período.",
  inv_excel_done: "Lista em Excel com {n} faturas guardada na pasta de exportação.",
  inv_bulk_help: "O que escolher aqui passa para todas as faturas escolhidas. O que ficar em \"Manter\" ou vazio não muda. Número, data e valores de cada uma ficam como estão.",
  inv_keep: "Manter", inv_bulk_apply: "Aplicar a {n} faturas", err_nothing_changed: "Escolha pelo menos uma coisa para mudar.",
  inv_bulk_done: "{n} faturas alteradas", inv_bulk_failed: "{n} não mudaram (ficheiro aberto noutro programa?)",
  inv_view_file: "Ver documento", inv_removed: "Fatura retirada. Pode desfazer."
});
Object.assign(T.en, {
  inv_excel: "Excel", inv_cat_all: "All categories", inv_chk_all: "To check: nothing", inv_chk_noamt: "No amount",
  inv_chk_notax: "No tax number", inv_chk_nonum: "No number", inv_chk_unpaid: "Not paid", inv_chk_dup: "Repeated",
  inv_bulk: "Change the ticked ones", inv_noamt_note: "{n} invoice(s) without an amount are not in the totals.", inv_see: "See",
  inv_no_nif: "no tax number", inv_dup_mark: "repeated?", inv_paid_toggle: "Click to mark as paid or not paid",
  inv_more: "Show more ({n} not shown)", inv_none_filter: "No invoice with this filter in this period.",
  inv_excel_done: "Excel list with {n} invoices saved in the export folder.",
  inv_bulk_help: "What you choose here goes to every ticked invoice. Anything left on \"Keep\" or empty does not change. Each one keeps its number, date and amounts.",
  inv_keep: "Keep", inv_bulk_apply: "Apply to {n} invoices", err_nothing_changed: "Choose at least one thing to change.",
  inv_bulk_done: "{n} invoices changed", inv_bulk_failed: "{n} did not change (file open in another program?)",
  inv_view_file: "See document", inv_removed: "Invoice removed. You can undo."
});
/* V1.5.5: accountant's list columns */
Object.assign(T.pt, {
  req_cols: "Colunas lidas", req_col_none: "Nenhuma",
  req_cols_help: "Se o programa leu uma coluna errada, escolha aqui qual é a data, o NIF, o número da fatura, o ATCUD, o nome e o valor, e leia outra vez. Uma coluna com número e ATCUD juntos pode ser escolhida para os dois.",
  req_reread: "Ler outra vez com estas colunas"
});
Object.assign(T.en, {
  req_cols: "Columns read", req_col_none: "None",
  req_cols_help: "If the program read a wrong column, choose here which one is the date, tax number, invoice number, ATCUD, name and amount, then read again. A column holding both number and ATCUD can be chosen for both.",
  req_reread: "Read again with these columns"
});
Object.assign(T.pt, {
  inv_intro: "Todas as faturas arquivadas, de despesa e de receita, de todos os anos: as que vieram do Invoice Archive e as arquivadas na Entrada. Procure, verifique o que falta, marque as que o contabilista pede e envie-as num zip.",
  inv_empty_all: "Ainda não há faturas no arquivo. Traga-as do Invoice Archive ou arquive-as na Entrada.",
  inv_elsewhere: "Há {n} faturas no arquivo fora deste filtro.", inv_see_all: "Ver todas"
});
Object.assign(T.en, {
  inv_intro: "Every filed invoice, expense and income, of every year: the ones brought from Invoice Archive and the ones filed in Entrada. Search, check what is missing, tick what the accountant asks for and send it in a zip.",
  inv_empty_all: "No invoices in the archive yet. Bring them from Invoice Archive or file them in Entrada.",
  inv_elsewhere: "There are {n} invoices in the archive outside this filter.", inv_see_all: "See all"
});
Object.assign(T.pt, {req_bar: "{f} encontradas e marcadas, {m} em falta.", req_see: "Ver resultado", req_close: "Fechar lista",
  req_close_q: "Fechar a lista do contabilista? As {n} faturas que ela marcou ficam desmarcadas. As faturas não mudam."});
Object.assign(T.en, {req_bar: "{f} found and ticked, {m} missing.", req_see: "See result", req_close: "Close list",
  req_close_q: "Close the accountant's list? The {n} invoices it ticked are unticked. The invoices themselves do not change."});
Object.assign(T.pt, {arq_open: "Abrir pasta do arquivo", show_in_folder: "Mostrar na pasta",
  q_saved_at: "Guardado {t}", q_draft_h: "Já tem dados escritos, guardados até arquivar", q_back_list: "Voltar à lista", q_focus: "Ecrã inteiro",
  q_focus_help: "Esc volta à lista. O que escrever fica guardado."});
Object.assign(T.en, {arq_open: "Open archive folder", show_in_folder: "Show in folder",
  q_saved_at: "Saved {t}", q_draft_h: "Has data typed in, kept until filed", q_back_list: "Back to the list", q_focus: "Full screen",
  q_focus_help: "Esc goes back to the list. What you type is kept."});
Object.assign(T.pt, {q_groups: "Mesmo fornecedor:", q_group_h: "Clique para selecionar todos deste fornecedor e editá-los juntos",
  q_n_ready: "{n} prontas", q_ready_all: "Arquivar todas as prontas ({n})", q_ready_q: "Arquivar já os {n} documentos que têm tudo preenchido? Os outros ficam na Entrada.",
  q_hint: "Encontrei «{p}» no texto de mais {n} documento(s) da Entrada.", q_hint_apply: "Dar este fornecedor aos {n}", q_hint_see: "Só selecionar para ver", q_hint_no: "Não são deste"});
Object.assign(T.en, {q_groups: "Same supplier:", q_group_h: "Click to select all of this supplier and edit them together",
  q_n_ready: "{n} ready", q_ready_all: "File all ready ones ({n})", q_ready_q: "File now the {n} documents that have everything filled in? The others stay in Entrada.",
  q_hint: "I found \"{p}\" in the text of {n} more document(s) in Entrada.", q_hint_apply: "Give this supplier to the {n}", q_hint_see: "Only select them to look", q_hint_no: "Not this supplier"});
Object.assign(T.pt, {q_view_strip: "Ver miniaturas em baixo", q_view_list: "Ver lista à esquerda", q_ck_h: "Marcar para trabalhar vários de uma vez", q_n_sel: "{n} marcados"});
Object.assign(T.en, {q_view_strip: "Small previews at the bottom", q_view_list: "List on the left", q_ck_h: "Tick to work on several at once", q_n_sel: "{n} ticked"});
Object.assign(T.pt, {queue_page_help: "Clique abre o documento, duplo clique abre em ecrã inteiro. Marque as caixas (ou arraste por cima) para tratar vários de uma vez. Enter arquiva."});
Object.assign(T.en, {queue_page_help: "Click opens the document, double click opens it full screen. Tick the boxes (or drag over them) to handle several at once. Enter files."});
Object.assign(T.pt, {q_groups: "Mesmo fornecedor ou pessoa:", q_dup_short: "Já arquivado", q_dup_all: "Descartar os {n} já arquivados",
  q_same_here: "«{p}» aparece em mais {n} documento(s) da Entrada.", q_same_sel2: "Selecionar os {n} para tratar juntos"});
Object.assign(T.en, {q_groups: "Same supplier or person:", q_dup_short: "Already filed", q_dup_all: "Discard the {n} already filed",
  q_same_here: "\"{p}\" is on {n} more document(s) in Entrada.", q_same_sel2: "Select the {n} to handle together"});
Object.assign(T.pt, {req_tabs: "Separadores:", req_tabs_read: "Ler os separadores marcados"});
Object.assign(T.en, {req_tabs: "Tabs:", req_tabs_read: "Read the ticked tabs"});
Object.assign(T.pt, {q_batch_title: "{n} documentos juntos", q_batch_ready: "{r} de {n} prontos a arquivar",
  q_batch_help: "Aqui o que é de cada um (número, data, valor, pago). À direita o que é comum a todos.",
  q_batch_peek: "Clique para ver o documento em grande", q_batch_out: "Tirar deste grupo", q_ready1: "Pronto"});
Object.assign(T.en, {q_batch_title: "{n} documents together", q_batch_ready: "{r} of {n} ready to file",
  q_batch_help: "Here what belongs to each one (number, date, amount, paid). On the right what they all share.",
  q_batch_peek: "Click to see the document large", q_batch_out: "Take out of this group", q_ready1: "Ready"});
Object.assign(T.pt, {q_many_help: "O que escrever aqui vale para todas as selecionadas. Um campo vazio não muda nada. O número, a data, o total e o pago de cada uma mudam-se na tabela ao lado."});
Object.assign(T.en, {q_many_help: "What you type here goes to all the selected ones. An empty field changes nothing. Each one's number, date, total and paid are changed in the table beside it."});
Object.assign(T.pt, {cat_type_ph: "Escreva ou escolha", q_many_help2: "O que escrever aqui vale para todos os selecionados. Um campo vazio não muda nada."});
Object.assign(T.en, {cat_type_ph: "Type or choose", q_many_help2: "What you type here goes to all the selected ones. An empty field changes nothing."});
Object.assign(T.pt, {q_batch_help2: "Aqui as datas de cada um. À direita o que é comum a todos (processo, tipo, entregue por)."});
Object.assign(T.en, {q_batch_help2: "Here each one's dates. On the right what they all share (process, type, delivered by)."});
/* V1.5.8: payment receipts, refresh */
Object.assign(T.pt, {pay_out: "Pagámos", pay_in: "Recebemos", pay_to: "Pago a (pessoa, fornecedor ou cliente)", pay_from: "Recebido de (pessoa, fornecedor ou cliente)",
  pay_amount: "Valor", pay_ref: "Referência da transferência (opcional)", pay_invoice: "Paga a fatura (opcional)", pay_invoice_none: "Nenhuma (só o comprovativo)",
  pay_help: "Não precisa de processo. Escolha a fatura que este pagamento paga e ela fica marcada como paga. O valor não entra nos totais, porque a fatura já conta.",
  pay_auto: "Escolhida a fatura por pagar com o mesmo valor. Pode mudar.", pay_proofs: "Comprovativos", pay_tag: "Comprovativo", pay_see_proof: "ver comprovativo",
  refresh_btn: "Atualizar", refreshed: "Atualizado: a Entrada foi lida outra vez."});
Object.assign(T.en, {pay_out: "We paid", pay_in: "We received", pay_to: "Paid to (person, supplier or client)", pay_from: "Received from (person, supplier or client)",
  pay_amount: "Amount", pay_ref: "Transfer reference (optional)", pay_invoice: "Pays the invoice (optional)", pay_invoice_none: "None (the receipt only)",
  pay_help: "No process needed. Choose the invoice this payment pays and it is marked paid. The amount is not added to the totals, since the invoice already counts.",
  pay_auto: "The unpaid invoice with the same amount was chosen. You can change it.", pay_proofs: "Receipts", pay_tag: "Receipt", pay_see_proof: "see receipt",
  refresh_btn: "Refresh", refreshed: "Refreshed: Entrada was read again."});
Object.assign(T.pt, {q_grp_pos: "{i} de {n} do grupo", q_grp_back: "Voltar ao grupo",
  q_batch_help: "Aqui o que é de cada um (número, data, valor, pago). Duplo clique numa linha abre esse documento sozinho. À direita o que é comum a todos.",
  q_batch_help2: "Aqui as datas de cada um. Duplo clique numa linha abre esse documento sozinho. À direita o que é comum a todos."});
Object.assign(T.en, {q_grp_pos: "{i} of {n} in the group", q_grp_back: "Back to the group",
  q_batch_help: "Here what belongs to each one (number, date, amount, paid). Double click a row to open that document alone. On the right what they all share.",
  q_batch_help2: "Here each one's dates. Double click a row to open that document alone. On the right what they all share."});
Object.assign(T.pt, {pay_to: "Pago a", pay_from: "Recebido de", pay_ref: "Referência", pay_who_ph: "Pessoa, fornecedor ou cliente"});
Object.assign(T.en, {pay_to: "Paid to", pay_from: "Received from", pay_ref: "Reference", pay_who_ph: "Person, supplier or client"});
Object.assign(T.pt, {found_by_person: "Sugerido: uma pessoa deste processo aparece no documento. Confirme", found_by_supplier: "Sugerido: os outros documentos deste fornecedor estão neste processo. Confirme"});
Object.assign(T.en, {found_by_person: "Suggested: a person of this process is on the document. Please confirm", found_by_supplier: "Suggested: this supplier's other documents are in this process. Please confirm"});
Object.assign(T.pt, {to_party_opt: "Sem processo: guardar na pasta de quem é (fornecedor, cliente ou pessoa)", to_party_who: "De quem é",
  to_party_role: "É um/a", role_supplier: "Fornecedor", role_client: "Cliente", role_person: "Pessoa",
  to_party_help: "Fica em Fornecedores, Clientes ou Pessoas / nome / Documentos / ano, e aparece na página dessa pessoa ou nas pesquisas pelo nome ou NIF."});
Object.assign(T.en, {to_party_opt: "No process: save in the folder of whom it belongs to (supplier, client or person)", to_party_who: "Whose it is",
  to_party_role: "It is a", role_supplier: "Supplier", role_client: "Client", role_person: "Person",
  to_party_help: "Saved in Suppliers, Clients or People / name / Documents / year, and shown on that person's page and in searches by name or tax number."});
Object.assign(T.pt, {to_party_opt: "Sem processo: pasta do fornecedor, cliente ou pessoa", in_folder_of: "Na pasta de {r}",
  pd_edit_help: "O ficheiro fica onde está. Mudam só os dados que o programa guarda e mostra."});
Object.assign(T.en, {to_party_opt: "No process: folder of the supplier, client or person", in_folder_of: "In the {r}'s folder",
  pd_edit_help: "The file stays where it is. Only the details the program keeps and shows change."});
Object.assign(T.pt, {in_folder_of: "Guardado na pasta: {r}"});
Object.assign(T.en, {in_folder_of: "Kept in the folder: {r}"});
Object.assign(T.pt, {to_party_opt: "Sem processo: pasta de quem é"});
Object.assign(T.en, {to_party_opt: "No process: the owner's folder"});
Object.assign(T.pt, {pp_company: "Fornecedor / cliente"});
Object.assign(T.en, {pp_company: "Supplier / client"});
Object.assign(T.pt, {q_dest: "Onde guardar", dest_proc: "Num processo", dest_party: "Na pasta de fornecedor, cliente ou pessoa"});
Object.assign(T.en, {q_dest: "Where to keep it", dest_proc: "In a process", dest_party: "In a supplier's, client's or person's folder"});
Object.assign(T.pt, {pay_none_amount: "Não há nenhuma fatura por pagar com este valor. Pode escolher outra da lista ou deixar só o comprovativo."});
Object.assign(T.en, {pay_none_amount: "No unpaid invoice has this amount. Choose another from the list or keep the receipt alone."});
Object.assign(T.pt, {rel_all: "Ver tudo", rel_all_of: "Tudo desta entidade", rel_title: "Tudo de {n}", rel_count: "{n} documentos", rel_invoices: "Faturas", rel_payments: "Comprovativos de pagamento",
  rel_folder: "Na pasta da entidade", rel_process: "Nos processos e outros", rel_unpaid: "Por pagar", rel_unpaid_n: "{n} por pagar", rel_by_text: "(o NIF aparece no documento)",
  rel_none: "Ainda não há nada arquivado desta entidade.", rel_zip: "Exportar tudo (zip)",
  rel_help: "Junta as faturas e comprovativos com este NIF ou nome, os documentos da pasta da entidade, os dos processos onde entra e qualquer documento onde o NIF aparece. Clique numa linha para abrir.",
  pay_has_proof: "Tem comprovativo de pagamento.", pay_found_n: "{n} fatura(s) por pagar com este valor. Escolha qual este comprovativo paga."});
Object.assign(T.en, {rel_all: "See all", rel_all_of: "All of this party", rel_title: "All of {n}", rel_count: "{n} documents", rel_invoices: "Invoices", rel_payments: "Payment receipts",
  rel_folder: "In their folder", rel_process: "In processes and other", rel_unpaid: "Unpaid", rel_unpaid_n: "{n} unpaid", rel_by_text: "(the NIF is in the document)",
  rel_none: "Nothing filed for this party yet.", rel_zip: "Export all (zip)",
  rel_help: "Brings together invoices and receipts with this NIF or name, the documents in their folder, those of the processes they are in and any document where the NIF appears. Click a row to open it.",
  pay_has_proof: "Has a payment receipt.", pay_found_n: "{n} unpaid invoice(s) with this amount. Choose which one this receipt pays."});
Object.assign(T.pt, {rel_in_invoices: "Abrir em Faturas", pa_help: "Os fornecedores e clientes vêm das faturas arquivadas. Clique num para ver tudo dele (faturas, comprovativos, documentos). Editar muda o nome que o programa usa nas faturas novas do mesmo NIF; mudar o NIF para o de outro fornecedor junta os dois."});
Object.assign(T.en, {rel_in_invoices: "Open in Invoices", pa_help: "Suppliers and clients come from the filed invoices. Click one to see everything of it (invoices, receipts, documents). Edit changes the name used for new invoices with the same tax number; changing the tax number to another supplier's merges the two."});
Object.assign(T.pt, {inv_excel_h: "A lista que está a ver, ou só as marcadas quando há marcadas"});
Object.assign(T.en, {inv_excel_h: "The list on screen, or only the ticked ones when some are ticked"});
Object.assign(T.pt, {req_reply_done: "No zip vai uma só lista: a do contabilista, a verde as faturas encontradas e enviadas (com o nome do ficheiro) e a vermelho as que faltam. Faturas enviadas que não estavam na lista ficam numa folha à parte."});
Object.assign(T.en, {req_reply_done: "The zip holds one list: the accountant's, green for the invoices found and sent (with the file name), red for those missing. Invoices sent that were not on the list are on a separate sheet."});

/* ---------------------------------------------------------------- Production Studio: the engine's "process" is a production project */
(function () {
  const pt = [[/\bprocessos\b/g, "projetos"], [/\bProcessos\b/g, "Projetos"], [/\bPROCESSOS\b/g, "PROJETOS"], [/\bprocesso\b/g, "projeto"], [/\bProcesso\b/g, "Projeto"], [/\bPROCESSO\b/g, "PROJETO"]];
  const en = [[/\bprocesses\b/g, "projects"], [/\bProcesses\b/g, "Projects"], [/\bprocess's\b/g, "project's"], [/\bprocess\b/g, "project"], [/\bProcess\b/g, "Project"], [/\bPROCESS\b/g, "PROJECT"]];
  const fix = (o, rules) => Object.keys(o).forEach(k => { if (typeof o[k] === "string") rules.forEach(([a, b]) => { o[k] = o[k].replace(a, b); }); });
  fix(T.pt, pt); fix(T.en, en);
})();

/* ---------------------------------------------------------------- Production Studio: production projects in place of properties */
Object.assign(T.pt, {
  tab_procs: "Projetos", tab_files: "Arquivo", proc_new: "Novo projeto", proc_edit: "Editar o projeto", proc_old: "Organizar um projeto antigo",
  proc_old_help: "Para um projeto já feito ou a meio: escolha a etapa em que está e largue depois os ficheiros que tem. As etapas anteriores ficam dadas como feitas.",
  pj_title: "Título do projeto", pj_title_ph: "Filme do hotel, campanha de verão...", pj_client: "Cliente", pj_client_tax: "NIF do cliente", pj_contact: "Contacto no cliente",
  pj_contact_ph: "Nome, email ou telefone", pj_location: "Local de rodagem", pj_shoot_from: "Rodagem de", pj_shoot_to: "Rodagem até", pj_delivery: "Data de entrega",
  pj_fee: "Valor do projeto", pj_currency: "Moeda", pj_proposal_ref: "Referência da proposta", pj_err_title: "Escreva o título do projeto.",
  pj_form_help: "O cliente entra na lista de clientes e fornecedores. As datas de rodagem e de entrega dão avisos na lista de projetos.",
  pj_shoot: "Rodagem", pj_delivery_s: "Entrega", pj_costs: "Custos", pj_invoiced: "Faturado", pj_margin: "Margem", pj_margin_pct: "Margem %",
  pj_budget_total: "Orçamento", pj_plan_margin: "Margem prevista (valor menos orçamento)", pj_received: "Recebido", pj_to_receive: "Por receber", pj_to_invoice: "Por faturar",
  pj_over_budget: "Os custos passaram o orçamento em {v}.", pj_budget_help: "Um valor por categoria. Os custos entram sozinhos das faturas de despesa ligadas ao projeto.",
  pj_vat_help: "Os custos contam sem IVA quando a fatura diz quanto IVA tem.", pj_parties: "Cliente e fornecedores", pj_supplier: "Fornecedor",
  pj_no_client: "Sem cliente. Escreva-o em Editar.", pj_no_suppliers: "Os fornecedores aparecem aqui com as faturas de despesa do projeto.",
  pj_fee_card: "Valor e pagamentos", pj_make_invoice: "Fazer a fatura", pj_add_invoice: "Juntar fatura emitida", pj_only_in_ps: "Só funciona dentro do Production Studio.",
  pj_write_agreement: "Escrever um contrato", pj_write_release: "Fazer uma release", pj_no_contracts: "Ainda não há contratos neste projeto.",
  pj_contracts_help: "Contratos, releases, autorizações de local e licenças de música do projeto. Os que faz em Documentos ficam aqui sozinhos; junte as cópias assinadas.",
  tab_finance: "Orçamento e custos", media_tab: "Fotos e vídeos", tab_contracts: "Contratos", al_shoot: "Rodagem", al_delivery: "Entrega", al_unpaid: "Fatura {n} por receber",
  board_empty: "Ainda não há projetos. Uma proposta feita em Documentos cria o projeto; também pode criar um aqui.", procs_none_q: "Nenhum projeto com estas palavras.",
  closed_none: "Ainda não há projetos fechados.", proc_close: "Fechar o projeto", proc_reopen: "Reabrir o projeto", proc_withdraw: "Projeto cancelado",
  proc_done: "Fechado", proc_withdrawn: "Cancelado", prop_delete: "Apagar o projeto", prop_dossier: "Dossiê em ZIP", process: "Projeto", processes: "Projetos",
  prop_add_docs: "Adicionar documentos", proc_drop: "Largue aqui os documentos deste projeto", all_done_close: "Está tudo feito neste projeto. Pode fechá-lo.",
});
Object.assign(T.en, {
  tab_procs: "Projects", tab_files: "Archive", proc_new: "New project", proc_edit: "Edit the project", proc_old: "Organize an old project",
  proc_old_help: "For a project already done or half way: choose the stage it is in, then drop the files you have. The stages before it count as done.",
  pj_title: "Project title", pj_title_ph: "Hotel film, summer campaign...", pj_client: "Client", pj_client_tax: "Client tax number", pj_contact: "Contact at the client",
  pj_contact_ph: "Name, email or phone", pj_location: "Shooting location", pj_shoot_from: "Shoot from", pj_shoot_to: "Shoot until", pj_delivery: "Delivery date",
  pj_fee: "Project fee", pj_currency: "Currency", pj_proposal_ref: "Proposal reference", pj_err_title: "Type the project title.",
  pj_form_help: "The client joins the list of clients and suppliers. The shoot and delivery dates give reminders on the list of projects.",
  pj_shoot: "Shoot", pj_delivery_s: "Delivery", pj_costs: "Costs", pj_invoiced: "Invoiced", pj_margin: "Margin", pj_margin_pct: "Margin %",
  pj_budget_total: "Budget", pj_plan_margin: "Planned margin (fee minus budget)", pj_received: "Received", pj_to_receive: "To receive", pj_to_invoice: "Left to invoice",
  pj_over_budget: "Costs are over the budget by {v}.", pj_budget_help: "One amount per category. Costs come in by themselves from the expense invoices linked to the project.",
  pj_vat_help: "Costs count without VAT when the invoice says how much VAT it has.", pj_parties: "Client and suppliers", pj_supplier: "Supplier",
  pj_no_client: "No client. Type it in Edit.", pj_no_suppliers: "Suppliers show here with the project's expense invoices.",
  pj_fee_card: "Fee and payments", pj_make_invoice: "Make the invoice", pj_add_invoice: "Add an issued invoice", pj_only_in_ps: "Works only inside Production Studio.",
  pj_write_agreement: "Write an agreement", pj_write_release: "Make a release", pj_no_contracts: "No contracts in this project yet.",
  pj_contracts_help: "Agreements, releases, location agreements and music licences of the project. Those you make in Documents come here by themselves; add the signed copies.",
  tab_finance: "Budget and costs", media_tab: "Photos and videos", tab_contracts: "Contracts", al_shoot: "Shoot", al_delivery: "Delivery", al_unpaid: "Invoice {n} not paid",
  board_empty: "No projects yet. A proposal made in Documents creates its project; you can also create one here.", procs_none_q: "No project with these words.",
  closed_none: "No closed projects yet.", proc_close: "Close the project", proc_reopen: "Reopen the project", proc_withdraw: "Project cancelled",
  proc_done: "Closed", proc_withdrawn: "Cancelled", prop_delete: "Delete the project", prop_dossier: "Dossier as ZIP", process: "Project", processes: "Projects",
  prop_add_docs: "Add documents", proc_drop: "Drop this project's documents here", all_done_close: "Everything in this project is done. You can close it.",
});
Object.assign(T.pt, {board_search2: "Procurar referência, título, cliente, local, ano", board_search: "Procurar referência, título, cliente",
  media_help: "As fotos ficam em Fotografias e os vídeos em Vídeos, dentro da pasta do projeto. Os originais no cartão ou no disco não são mexidos.",
  dest_proc: "Num projeto", dest_party: "Na pasta de um cliente ou fornecedor", type_search_ph: "Escreva o documento: call sheet, release, contrato...",
  docs_search: "Procurar: tipo, projeto, cliente, número, nome do ficheiro ou palavras dentro do documento",
  exp_props_note: "Só as faturas vão para o contabilista. Os documentos dos projetos saem no dossiê em zip de cada projeto.",
  tab_parties: "Clientes e fornecedores", prov_client: "Cliente", prov_supplier: "Fornecedor", prov_other: "Outro"});
Object.assign(T.en, {board_search2: "Search reference, title, client, location, year", board_search: "Search reference, title, client",
  media_help: "Photos go to Photos and videos to Videos, inside the project folder. The originals on the card or disk are not touched.",
  dest_proc: "In a project", dest_party: "In a client's or supplier's folder", type_search_ph: "Type the document: call sheet, release, agreement...",
  docs_search: "Search: type, project, client, number, file name or words inside the document",
  exp_props_note: "Only invoices go to the accountant. Project documents go out with each project's dossier zip.",
  tab_parties: "Clients and suppliers", prov_client: "Client", prov_supplier: "Supplier", prov_other: "Other"});
Object.assign(T.pt, {cp_search_pj: "Procurar tipo, cliente, projeto", cp_parties_pj: "Com quem", cp_none_pj: "Ainda não há contratos. Faça um em Documentos (Contrato ou Release) ou largue as cópias assinadas na Entrada.", ct_no_process: "Sem projeto"});
Object.assign(T.en, {cp_search_pj: "Search kind, client, project", cp_parties_pj: "With", cp_none_pj: "No contracts yet. Make one in Documents (Agreement or Release) or drop the signed copies in Inbox.", ct_no_process: "No project"});
Object.assign(T.pt, {pj_ref_card: "Referência dos projetos", pj_ref_help: "Cada projeto recebe a referência seguinte, a contagem recomeça todos os anos: {x}. Uma palavra nova só vale para projetos novos.",
  biz_code: "Palavra na referência", biz_next: "Próxima", set_props: "Projetos"});
Object.assign(T.en, {pj_ref_card: "Project references", pj_ref_help: "Each project gets the next reference; the count starts again every year: {x}. A new word only applies to new projects.",
  biz_code: "Word in the reference", biz_next: "Next", set_props: "Projects"});
Object.assign(T.pt, {al_tax: "Prazo de imposto"}); Object.assign(T.en, {al_tax: "Tax deadline"});
Object.assign(T.pt, {dk_prop: "Proposta", dk_clsht: "Folha de serviço", dk_shtlst: "Shotlist", dk_prpt: "Relatório", dk_rls: "Release", dk_lsa: "Contrato", dk_aud: "Notas de áudio", dk_inv: "Fatura (Faturação)",
  dk_help: "O documento abre no separador Documentos com o projeto escolhido. Quando o gerar, fica arquivado no projeto sozinho."});
Object.assign(T.en, {dk_prop: "Proposal", dk_clsht: "Call sheet", dk_shtlst: "Shotlist", dk_prpt: "Report", dk_rls: "Release", dk_lsa: "Agreement", dk_aud: "Audio notes", dk_inv: "Invoice (Billing)",
  dk_help: "The document opens in the Documents tab with the project chosen. When you generate it, it is filed in the project by itself."});
Object.assign(T.pt, {err_prop_ref: "Dê uma referência ao projeto.", err_prop_ref_used: "Outro projeto já tem esta referência.", err_prop_missing: "Escolha o projeto.",
  property: "Projeto", prop_dossier_help: "{n} documento(s), nas suas pastas, com a lista de documentos em Excel. Para enviar ao cliente ou guardar.",
  req_intro: "Para completar o nosso dossiê deste projeto, precisamos de uma cópia de:", req_no_mediator: "", board_none: "Nenhum projeto encontrado.",
  co_h_ref: "Referências dos projetos", co_ref_help: "Cada projeto novo recebe a referência seguinte, por exemplo {x}. A contagem recomeça todos os anos."});
Object.assign(T.en, {err_prop_ref: "Give the project a reference.", err_prop_ref_used: "Another project already has this reference.", err_prop_missing: "Choose the project.",
  property: "Project", prop_dossier_help: "{n} document(s), in their folders, with the document checklist in Excel. To send to the client or to keep.",
  req_intro: "To complete our file for this project, we need a copy of:", req_no_mediator: "", board_none: "No project found.",
  co_h_ref: "Project references", co_ref_help: "Each new project gets the next reference, for example {x}. The count starts again every year."});
Object.assign(T.pt, {pj_party_col: "Cliente / fornecedor"}); Object.assign(T.en, {pj_party_col: "Client / supplier"});
/* V3.1.0: payment plan, shoot days, deliverables, project types, old projects */
Object.assign(T.en, {pl_title: "Payment plan", pl_preset_full: "100%", pl_preset_50_50: "50 / 50", pl_preset_30_40_30: "30 / 40 / 30", pl_preset_monthly: "Monthly",
  pl_own: "Own plan", pl_line: "Payment", pl_invoice: "Invoice", pl_make_invoice: "Make the invoice", pl_total: "Plan total", pl_fee: "fee",
  pl_not_100: "the percentages add up to {n} %, not 100 %", pl_no_fee: "type the fee in Edit the project, the percentages need it",
  pl_empty: "No payment plan yet. Pick one above: 100% at delivery, 50% at signing and 50% at delivery, 30/40/30, or monthly for a retainer.",
  pl_replace: "Replace the payment plan of this project?", pl_months_q: "How many months?", pl_start_q: "First payment on ({f})",
  pl_edit_help: "Each line is a percentage of the fee or a fixed amount, due at signing (date of the agreement), at the first shoot day, at delivery or on a date. Invoices of the project are matched to the lines in order.",
  pl_label: "Label", pl_label_ph: "Deposit", pl_amount: "Amount", pl_or_amount: "or amount", pl_when: "Due", pl_date: "Date", pl_add: "Line", pl_err_date: "Check the dates: a line due on a date needs one.",
  pl_planned: "Planned", pl_late: "Late", pl_invoiced: "Invoiced", pl_paid: "Paid",
  due_signing: "At signing", due_date: "On a date", due_shoot: "At the shoot", due_delivery: "At delivery",
  pl_offer_delivery: "Delivered. Make the invoice of \"{l}\" ({v}) now?",
  dy_title: "Shoot days", dy_day: "Day", dy_no_date: "no date yet", dy_add: "Shoot day", dy_edit: "Edit the shoot day", dy_date: "Date", dy_call: "Crew call",
  dy_location: "Location", dy_note: "Note", dy_crew: "Crew and gear", dy_crew_help: "Freelancers, talent and rented gear booked for this day. The program warns when the same one is booked on another project the same day.",
  dy_crew_ph: "Name (a saved supplier is suggested)", dy_role_ph: "Role or gear", dy_crew_add: "Crew or gear", dy_clash: "Booked elsewhere the same day",
  dy_empty: "No shoot day yet. Add one per day: a project can have one day, or a day now and another in February.", dy_del_q: "Remove this shoot day?",
  dy_help: "The first and the last day set the project's shoot dates. A shoot day within 7 days is a reminder on the list of projects.",
  pj_make_callsheet: "Make a call sheet", pj_make_shotlist: "Make a shotlist", pj_receive_phone: "Receive from phone", pj_by_days: "Set in Shoot days",
  dv_title: "Deliverables", dv_add: "Deliverable", dv_edit: "Edit the deliverable", dv_name: "Name", dv_name_ph: "Hero film 90 s, 3 reels, 40 photos", dv_version: "Version",
  dv_due: "Due", dv_delivered: "Delivered", dv_approved: "Approved", dv_rounds: "Revisions", dv_rounds_used: "Revision rounds used", dv_rounds_incl: "Rounds included",
  dv_round_add: "One more revision round", dv_over: "{n} round(s) over what the agreement includes: these can be invoiced", dv_waiting: "Waiting for approval", dv_in_work: "In work",
  dv_empty: "No deliverable yet. List what the client receives, with the revision rounds the agreement includes.", dv_del_q: "Remove this deliverable?",
  dv_help: "+1 counts a round of changes. Past the rounds included, the project shows it in red, so extra rounds are not given away.",
  pj_type: "Type of project", pj_type_none: "All documents", pj_footage: "Footage folder", pj_footage_ph: "Where the raw footage is kept",
  al_payment: "Payment due", al_shoot_day: "Shoot day"});
Object.assign(T.pt, {pl_title: "Plano de pagamentos", pl_preset_full: "100%", pl_preset_50_50: "50 / 50", pl_preset_30_40_30: "30 / 40 / 30", pl_preset_monthly: "Mensal",
  pl_own: "Plano próprio", pl_line: "Pagamento", pl_invoice: "Fatura", pl_make_invoice: "Fazer a fatura", pl_total: "Total do plano", pl_fee: "valor acordado",
  pl_not_100: "as percentagens somam {n} %, não 100 %", pl_no_fee: "escreva o valor acordado em Editar o projeto, as percentagens precisam dele",
  pl_empty: "Ainda sem plano de pagamentos. Escolha um acima: 100% na entrega, 50% na adjudicação e 50% na entrega, 30/40/30, ou mensal para uma avença.",
  pl_replace: "Substituir o plano de pagamentos deste projeto?", pl_months_q: "Quantos meses?", pl_start_q: "Primeiro pagamento a ({f})",
  pl_edit_help: "Cada linha é uma percentagem do valor acordado ou um valor fixo, a pagar na adjudicação (data do contrato), no primeiro dia de rodagem, na entrega ou numa data. As faturas do projeto são ligadas às linhas por ordem.",
  pl_label: "Descrição", pl_label_ph: "Adiantamento", pl_amount: "Valor", pl_or_amount: "ou valor", pl_when: "Quando", pl_date: "Data", pl_add: "Linha", pl_err_date: "Verifique as datas: uma linha numa data precisa dela.",
  pl_planned: "Previsto", pl_late: "Atrasado", pl_invoiced: "Faturado", pl_paid: "Pago",
  due_signing: "Na adjudicação", due_date: "Numa data", due_shoot: "Na rodagem", due_delivery: "Na entrega",
  pl_offer_delivery: "Entregue. Fazer já a fatura de \"{l}\" ({v})?",
  dy_title: "Dias de rodagem", dy_day: "Dia", dy_no_date: "sem data", dy_add: "Dia de rodagem", dy_edit: "Editar o dia de rodagem", dy_date: "Data", dy_call: "Hora de chamada",
  dy_location: "Local", dy_note: "Nota", dy_crew: "Equipa e material", dy_crew_help: "Freelancers, talento e material alugado para este dia. O programa avisa quando o mesmo está noutro projeto no mesmo dia.",
  dy_crew_ph: "Nome (um fornecedor guardado é sugerido)", dy_role_ph: "Função ou material", dy_crew_add: "Equipa ou material", dy_clash: "Já marcado noutro projeto no mesmo dia",
  dy_empty: "Ainda sem dias de rodagem. Junte um por dia: um projeto pode ter um dia, ou um dia agora e outro em fevereiro.", dy_del_q: "Remover este dia de rodagem?",
  dy_help: "O primeiro e o último dia dão as datas de rodagem do projeto. Um dia de rodagem nos próximos 7 dias aparece como lembrete na lista de projetos.",
  pj_make_callsheet: "Fazer uma folha de serviço", pj_make_shotlist: "Fazer uma lista de planos", pj_receive_phone: "Receber do telemóvel", pj_by_days: "Definido em Dias de rodagem",
  dv_title: "Entregáveis", dv_add: "Entregável", dv_edit: "Editar o entregável", dv_name: "Nome", dv_name_ph: "Filme principal 90 s, 3 reels, 40 fotos", dv_version: "Versão",
  dv_due: "Prazo", dv_delivered: "Entregue", dv_approved: "Aprovado", dv_rounds: "Revisões", dv_rounds_used: "Rondas de revisão usadas", dv_rounds_incl: "Rondas incluídas",
  dv_round_add: "Mais uma ronda de revisão", dv_over: "{n} ronda(s) além do que o contrato inclui: podem ser faturadas", dv_waiting: "À espera de aprovação", dv_in_work: "Em curso",
  dv_empty: "Ainda sem entregáveis. Liste o que o cliente recebe, com as rondas de revisão que o contrato inclui.", dv_del_q: "Remover este entregável?",
  dv_help: "+1 conta uma ronda de alterações. Passadas as rondas incluídas, o projeto mostra-o a vermelho, para não oferecer rondas a mais.",
  pj_type: "Tipo de projeto", pj_type_none: "Todos os documentos", pj_footage: "Pasta das gravações", pj_footage_ph: "Onde estão as gravações em bruto",
  al_payment: "Pagamento a receber", al_shoot_day: "Dia de rodagem"});
Object.assign(T.en, {pt_title: "Types of project", pt_help: "A type decides which documents a project asks for. Pick it when you create the project (or later in Edit the project). A document can still be switched off on one project with Not applicable.",
  pt_not_asked: "Not asked for:", pt_add: "Type", pt_name_ph: "Name of the type", pt_reset: "Back to the starting types", pt_reset_q: "Go back to Simple shoot, Multi-day production and Monthly retainer?",
  pt_rounds: "Revision rounds included in a deliverable (unless the agreement says otherwise)"});
Object.assign(T.pt, {pt_title: "Tipos de projeto", pt_help: "O tipo decide que documentos um projeto pede. Escolha-o ao criar o projeto (ou depois em Editar o projeto). Um documento pode na mesma ser desligado num projeto com Não se aplica.",
  pt_not_asked: "Não pede:", pt_add: "Tipo", pt_name_ph: "Nome do tipo", pt_reset: "Voltar aos tipos de origem", pt_reset_q: "Voltar a Rodagem simples, Produção com vários dias e Avença mensal?",
  pt_rounds: "Rondas de revisão incluídas num entregável (salvo outra indicação no contrato)"});
Object.assign(T.en, {pl_edit: "Edit the plan"}); Object.assign(T.pt, {pl_edit: "Editar o plano"});
Object.assign(T.en, {op_title: "Old projects", op_intro: "Choose the folder of a project you did before using the program, or a folder holding several project folders. Every document is read: client, fee, shoot and delivery dates, payment terms, invoices. You check everything before anything is filed.",
  op_pick: "Choose a folder", op_by_hand: "Type one in by hand", op_pick_help: "References already used (EV-PROP-2025-0031 and the others) stay as they are, and the counters move past them. Footage and RAW files stay where they are: the project keeps a link to the folder.",
  op_no_window: "The folder window opens only inside the program.", op_none: "No document found in that folder (PDF or Word).", op_sending: "Reading the documents of the dropped folder ({n} files)...",
  op_reading: "Reading the folders...", op_reading_n: "Reading project {a} of {b}...", op_review: "Check the projects found", op_review_help: "Each line is one folder. Correct what was misread, untick what should not be imported, then Import. Closed (Paid) files the project in the archive of its year.",
  op_n_docs: "{n} document(s)", op_n_inv: "{n} invoice(s)", op_n_photos: "{n} photo(s)", op_footage: "{n} footage file(s), {s}, left in place and linked",
  op_footage_drop: "{n} footage file(s) not sent: choose the folder with the button to link it", op_known: "{n} already in the archive (skipped)",
  op_ref_new: "empty: a new reference", op_ref_used: "Another project already has this reference", op_ref_kept: "Kept as it was", op_stage: "Stage reached", op_closed: "Closed (Paid)",
  op_no_terms: "none found: set it on the project later", op_files: "Files and how they were read", op_inc: "Invoice issued", op_exp: "Expense",
  op_copy_photos: "Copy the photos into the projects too (they stay in the old folder anyway)", op_import: "Import", op_none_chosen: "Tick at least one project.",
  op_err_days: "Check the shoot dates of {p}: one date per day, separated by commas.", op_importing: "Importing...", op_importing_n: "Importing project {a} of {b}...",
  op_done: "Old projects imported", op_done_line: "{d} document(s), {i} invoice(s) filed", op_failed: "Not imported",
  op_drop_q: "Import {f} as old project(s)? The documents are read and you check everything before anything is filed. Cancel puts the documents in the Inbox instead.",
  op_busy: "A reading or an import is already running.", op_not_ready: "Read the folders first.", err_folder: "Choose a folder."});
Object.assign(T.pt, {op_title: "Projetos antigos", op_intro: "Escolha a pasta de um projeto feito antes de usar o programa, ou uma pasta com várias pastas de projetos. Cada documento é lido: cliente, valor, datas de rodagem e de entrega, condições de pagamento, faturas. Verifica tudo antes de alguma coisa ser arquivada.",
  op_pick: "Escolher uma pasta", op_by_hand: "Escrever um à mão", op_pick_help: "As referências já usadas (EV-PROP-2025-0031 e as outras) ficam como estão, e as contagens passam à frente delas. As gravações e os RAW ficam onde estão: o projeto guarda a ligação à pasta.",
  op_no_window: "A janela de pastas só abre dentro do programa.", op_none: "Nenhum documento encontrado nessa pasta (PDF ou Word).", op_sending: "A ler os documentos da pasta largada ({n} ficheiros)...",
  op_reading: "A ler as pastas...", op_reading_n: "A ler o projeto {a} de {b}...", op_review: "Verifique os projetos encontrados", op_review_help: "Cada linha é uma pasta. Corrija o que foi mal lido, desmarque o que não deve ser importado, e depois Importar. Fechado (Pago) arquiva o projeto no arquivo do seu ano.",
  op_n_docs: "{n} documento(s)", op_n_inv: "{n} fatura(s)", op_n_photos: "{n} fotografia(s)", op_footage: "{n} ficheiro(s) de gravação, {s}, ficam no lugar com ligação",
  op_footage_drop: "{n} ficheiro(s) de gravação não enviados: escolha a pasta com o botão para os ligar", op_known: "{n} já no arquivo (ignorados)",
  op_ref_new: "vazio: uma referência nova", op_ref_used: "Outro projeto já tem esta referência", op_ref_kept: "Mantida como estava", op_stage: "Fase atingida", op_closed: "Fechado (Pago)",
  op_no_terms: "nenhum encontrado: defina-o no projeto depois", op_files: "Ficheiros e como foram lidos", op_inc: "Fatura emitida", op_exp: "Despesa",
  op_copy_photos: "Copiar também as fotografias para os projetos (ficam na pasta antiga de qualquer forma)", op_import: "Importar", op_none_chosen: "Marque pelo menos um projeto.",
  op_err_days: "Verifique as datas de rodagem de {p}: uma data por dia, separadas por vírgulas.", op_importing: "A importar...", op_importing_n: "A importar o projeto {a} de {b}...",
  op_done: "Projetos antigos importados", op_done_line: "{d} documento(s), {i} fatura(s) arquivados", op_failed: "Não importado",
  op_drop_q: "Importar {f} como projeto(s) antigo(s)? Os documentos são lidos e verifica tudo antes de alguma coisa ser arquivada. Cancelar põe os documentos na Inbox.",
  op_busy: "Já está a decorrer uma leitura ou uma importação.", op_not_ready: "Leia primeiro as pastas.", err_folder: "Escolha uma pasta."});
Object.assign(T.en, {op_fee: "Fee", pt_rounds: "Revision rounds included", pt_rounds_help: "A new deliverable starts with this number, unless the agreement says otherwise."});
Object.assign(T.pt, {op_fee: "Valor", pt_rounds: "Rondas de revisão incluídas", pt_rounds_help: "Um entregável novo começa com este número, salvo outra indicação no contrato."});
Object.assign(T.en, {cal_title: "Calendar", cal_month: "Month", cal_week: "Week", cal_export: "Export to my calendar (.ics)", cal_more: "more", cal_delivery: "Delivery",
  cal_k_shoot: "Shoot days", cal_k_delivery: "Project deliveries", cal_k_deliv: "Deliverables due", cal_k_payment: "Payments", cal_k_task: "Tasks", cal_k_tax: "Tax deadlines",
  cal_help: "Click an item to open its project. Drag a shoot day to another day to move it. Click an empty day to add a shoot day to a project. A red outline is crew or gear booked on another project the same day.",
  cal_moved: "Shoot day moved from {a} to {b}", cal_add_q: "Shoot day on {d}", cal_project: "Project",
  cal_exported: "{n} dates saved in {p}. Open the file on your phone or import it in Google Calendar or Outlook; export again after changes."});
Object.assign(T.pt, {cal_title: "Calendário", cal_month: "Mês", cal_week: "Semana", cal_export: "Exportar para o meu calendário (.ics)", cal_more: "mais", cal_delivery: "Entrega",
  cal_k_shoot: "Dias de rodagem", cal_k_delivery: "Entregas de projeto", cal_k_deliv: "Entregáveis", cal_k_payment: "Pagamentos", cal_k_task: "Tarefas", cal_k_tax: "Prazos fiscais",
  cal_help: "Clique num item para abrir o projeto. Arraste um dia de rodagem para outro dia para o mudar. Clique num dia vazio para juntar um dia de rodagem a um projeto. Um contorno vermelho é equipa ou material marcado noutro projeto no mesmo dia.",
  cal_moved: "Dia de rodagem mudado de {a} para {b}", cal_add_q: "Dia de rodagem a {d}", cal_project: "Projeto",
  cal_exported: "{n} datas guardadas em {p}. Abra o ficheiro no telemóvel ou importe-o no Google Calendar ou no Outlook; exporte de novo depois de alterações."});

Object.assign(T.en, {"cal_title": "Calendar", "cal_today": "Today", "cal_all_projects": "All projects", "cal_no_project": "No project (stand-alone)", "cal_month": "Month", "cal_week": "Week", "cal_list": "List", "cal_new": "New event", "cal_export": "Export (.ics)", "cal_help": "Click a day to add something. Right-click a day or an event for more. Drag an event to another day to move it. Dashed events come from the projects (shoot days, deliveries, payment plans, invoices).", "cal_more": "more", "cal_empty": "Nothing in this period.", "cal_not_movable": "This date comes from the project and is set there.", "cal_moved": "Moved.", "cal_saved": "Saved.", "cal_edit": "Edit event", "cal_details": "Details", "cal_done": "Done", "cal_undone": "Not done", "cal_dup": "Duplicate", "cal_move_to": "Move to another day...", "cal_open_project": "Open the project", "cal_delete": "Delete", "cal_delete_q": "Delete this event?", "cal_dup_ok": "Duplicated.", "cal_derived": "This date comes from the project. Change it there, or move it here when it is a fixed date.", "cal_what": "What", "cal_what_ph": "Title", "cal_date": "Date", "cal_to": "Until (optional)", "cal_from_time": "From", "cal_to_time": "To", "cal_link": "Link to a project", "cal_note": "Note", "cal_open_week": "Open this week", "cal_open_cal": "Open the calendar", "cal_prj_hint": "Everything dated in this project, and every event you linked to it from the calendar.", "ck_shoot": "Shoot", "ck_meeting": "Meeting", "ck_due": "Invoice due", "ck_payment": "Payment", "ck_delivery": "Delivery", "ck_deadline": "Deadline", "ck_other": "Other", "cal_add_shoot": "Add a shoot", "cal_add_meeting": "Add a meeting", "cal_add_due": "Add an invoice due", "cal_add_payment": "Add a payment (paid or received)", "cal_add_delivery": "Add a delivery", "cal_add_deadline": "Add a deadline", "cal_add_other": "Add a note", "cal_src_event": "Calendar", "cal_src_shoot": "Shoot day", "cal_src_deliverable": "Deliverable", "cal_src_delivery": "Delivery date", "cal_src_plan": "Payment plan", "cal_src_invoice": "Invoice"});
Object.assign(T.pt, {"cal_title": "Calendário", "cal_today": "Hoje", "cal_all_projects": "Todos os projetos", "cal_no_project": "Sem projeto (avulso)", "cal_month": "Mês", "cal_week": "Semana", "cal_list": "Lista", "cal_new": "Novo evento", "cal_export": "Exportar (.ics)", "cal_help": "Clique num dia para acrescentar algo. Botão direito num dia ou evento para mais opções. Arraste um evento para outro dia para o mover. Os eventos a tracejado vêm dos projetos (dias de rodagem, entregas, planos de pagamento, faturas).", "cal_more": "mais", "cal_empty": "Nada neste período.", "cal_not_movable": "Esta data vem do projeto e define-se lá.", "cal_moved": "Movido.", "cal_saved": "Guardado.", "cal_edit": "Editar evento", "cal_details": "Detalhes", "cal_done": "Concluído", "cal_undone": "Não concluído", "cal_dup": "Duplicar", "cal_move_to": "Mover para outro dia...", "cal_open_project": "Abrir o projeto", "cal_delete": "Apagar", "cal_delete_q": "Apagar este evento?", "cal_dup_ok": "Duplicado.", "cal_derived": "Esta data vem do projeto. Altere-a lá, ou mova-a aqui quando for uma data fixa.", "cal_what": "O quê", "cal_what_ph": "Título", "cal_date": "Data", "cal_to": "Até (opcional)", "cal_from_time": "Das", "cal_to_time": "Às", "cal_link": "Ligar a um projeto", "cal_note": "Nota", "cal_open_week": "Abrir esta semana", "cal_open_cal": "Abrir o calendário", "cal_prj_hint": "Tudo o que tem data neste projeto e cada evento que ligou a ele a partir do calendário.", "ck_shoot": "Rodagem", "ck_meeting": "Reunião", "ck_due": "Fatura a vencer", "ck_payment": "Pagamento", "ck_delivery": "Entrega", "ck_deadline": "Prazo", "ck_other": "Outro", "cal_add_shoot": "Acrescentar rodagem", "cal_add_meeting": "Acrescentar reunião", "cal_add_due": "Acrescentar fatura a vencer", "cal_add_payment": "Acrescentar pagamento (pago ou recebido)", "cal_add_delivery": "Acrescentar entrega", "cal_add_deadline": "Acrescentar prazo", "cal_add_other": "Acrescentar nota", "cal_src_event": "Calendário", "cal_src_shoot": "Dia de rodagem", "cal_src_deliverable": "Entregável", "cal_src_delivery": "Data de entrega", "cal_src_plan": "Plano de pagamento", "cal_src_invoice": "Fatura"});
Object.assign(T.fr, {"cal_title": "Calendrier", "cal_today": "Aujourd'hui", "cal_all_projects": "Tous les projets", "cal_no_project": "Sans projet (libre)", "cal_month": "Mois", "cal_week": "Semaine", "cal_list": "Liste", "cal_new": "Nouvel événement", "cal_export": "Exporter (.ics)", "cal_help": "Cliquez sur un jour pour ajouter quelque chose. Clic droit sur un jour ou un événement pour plus d'options. Glissez un événement vers un autre jour pour le déplacer. Les événements en pointillés viennent des projets (jours de tournage, livraisons, plans de paiement, factures).", "cal_more": "de plus", "cal_empty": "Rien sur cette période.", "cal_not_movable": "Cette date vient du projet et se règle là-bas.", "cal_moved": "Déplacé.", "cal_saved": "Enregistré.", "cal_edit": "Modifier l'événement", "cal_details": "Détails", "cal_done": "Terminé", "cal_undone": "Pas terminé", "cal_dup": "Dupliquer", "cal_move_to": "Déplacer vers un autre jour...", "cal_open_project": "Ouvrir le projet", "cal_delete": "Supprimer", "cal_delete_q": "Supprimer cet événement ?", "cal_dup_ok": "Dupliqué.", "cal_derived": "Cette date vient du projet. Changez-la là-bas, ou déplacez-la ici si c'est une date fixe.", "cal_what": "Quoi", "cal_what_ph": "Titre", "cal_date": "Date", "cal_to": "Jusqu'au (facultatif)", "cal_from_time": "De", "cal_to_time": "À", "cal_link": "Lier à un projet", "cal_note": "Note", "cal_open_week": "Ouvrir cette semaine", "cal_open_cal": "Ouvrir le calendrier", "cal_prj_hint": "Tout ce qui est daté dans ce projet, et chaque événement que vous lui avez lié depuis le calendrier.", "ck_shoot": "Tournage", "ck_meeting": "Réunion", "ck_due": "Facture à échéance", "ck_payment": "Paiement", "ck_delivery": "Livraison", "ck_deadline": "Délai", "ck_other": "Autre", "cal_add_shoot": "Ajouter un tournage", "cal_add_meeting": "Ajouter une réunion", "cal_add_due": "Ajouter une facture à échéance", "cal_add_payment": "Ajouter un paiement (payé ou reçu)", "cal_add_delivery": "Ajouter une livraison", "cal_add_deadline": "Ajouter un délai", "cal_add_other": "Ajouter une note", "cal_src_event": "Calendrier", "cal_src_shoot": "Jour de tournage", "cal_src_deliverable": "Livrable", "cal_src_delivery": "Date de livraison", "cal_src_plan": "Plan de paiement", "cal_src_invoice": "Facture"});
Object.assign(T.es, {"cal_title": "Calendario", "cal_today": "Hoy", "cal_all_projects": "Todos los proyectos", "cal_no_project": "Sin proyecto (suelto)", "cal_month": "Mes", "cal_week": "Semana", "cal_list": "Lista", "cal_new": "Nuevo evento", "cal_export": "Exportar (.ics)", "cal_help": "Haga clic en un día para añadir algo. Clic derecho en un día o evento para más opciones. Arrastre un evento a otro día para moverlo. Los eventos con línea discontinua vienen de los proyectos (días de rodaje, entregas, planes de pago, facturas).", "cal_more": "más", "cal_empty": "Nada en este período.", "cal_not_movable": "Esta fecha viene del proyecto y se define allí.", "cal_moved": "Movido.", "cal_saved": "Guardado.", "cal_edit": "Editar evento", "cal_details": "Detalles", "cal_done": "Hecho", "cal_undone": "No hecho", "cal_dup": "Duplicar", "cal_move_to": "Mover a otro día...", "cal_open_project": "Abrir el proyecto", "cal_delete": "Borrar", "cal_delete_q": "¿Borrar este evento?", "cal_dup_ok": "Duplicado.", "cal_derived": "Esta fecha viene del proyecto. Cámbiela allí, o muévala aquí si es una fecha fija.", "cal_what": "Qué", "cal_what_ph": "Título", "cal_date": "Fecha", "cal_to": "Hasta (opcional)", "cal_from_time": "Desde", "cal_to_time": "Hasta", "cal_link": "Vincular a un proyecto", "cal_note": "Nota", "cal_open_week": "Abrir esta semana", "cal_open_cal": "Abrir el calendario", "cal_prj_hint": "Todo lo que tiene fecha en este proyecto y cada evento que vinculó desde el calendario.", "ck_shoot": "Rodaje", "ck_meeting": "Reunión", "ck_due": "Factura a vencer", "ck_payment": "Pago", "ck_delivery": "Entrega", "ck_deadline": "Plazo", "ck_other": "Otro", "cal_add_shoot": "Añadir un rodaje", "cal_add_meeting": "Añadir una reunión", "cal_add_due": "Añadir una factura a vencer", "cal_add_payment": "Añadir un pago (pagado o recibido)", "cal_add_delivery": "Añadir una entrega", "cal_add_deadline": "Añadir un plazo", "cal_add_other": "Añadir una nota", "cal_src_event": "Calendario", "cal_src_shoot": "Día de rodaje", "cal_src_deliverable": "Entregable", "cal_src_delivery": "Fecha de entrega", "cal_src_plan": "Plan de pago", "cal_src_invoice": "Factura"});
Object.assign(T.en, {ck_tax: "Tax deadline", ck_task: "Task", cal_as_shoot_day: "Also create it as a shoot day of the project"});
Object.assign(T.pt, {ck_tax: "Prazo fiscal", ck_task: "Tarefa", cal_as_shoot_day: "Criar também como dia de rodagem do projeto"});
Object.assign(T.fr, {ck_tax: "Échéance fiscale", ck_task: "Tâche", cal_as_shoot_day: "Créer aussi comme jour de tournage du projet"});
Object.assign(T.es, {ck_tax: "Plazo fiscal", ck_task: "Tarea", cal_as_shoot_day: "Crear también como día de rodaje del proyecto"});
Object.assign(T.en, {"pl_help_click": "Click a line to edit it, right-click for more. Tick the box when it is paid.", "pl_mark_paid": "Mark as paid", "pl_mark_unpaid": "Mark as not paid", "pl_edit_line": "Edit this line", "pl_open_inv": "Open the invoice", "pl_dup_line": "Duplicate this line", "pl_del_line": "Remove this line", "pl_del_line_q": "Remove this payment line? Tasks that point at it stay, without the link.", "pl_paid_on": "Paid", "tk_add_about": "Add a task about this", "tk_pay_pre": "Payment:", "tk_deliver_pre": "Deliver", "tk_check_pre": "Check the invoice of", "tk_edit": "Edit task", "tk_new": "New task", "tk_title": "Task", "tk_stage": "Step", "tk_link_to": "Link to", "tk_no_link": "Nothing (free task)", "tk_link_plan": "Payment line", "tk_link_expense": "Cost", "tk_link_day": "Shoot day", "tk_link_deliv": "Deliverable", "tk_link_doc": "Document", "tk_link_event": "Calendar", "tk_auto_hint_plan": "Ticking the task marks the payment as paid, and the other way round.", "tk_auto_hint_expense": "Ticking the task marks the cost as paid, and the other way round.", "tk_auto_hint_deliv": "Ticking the task marks the deliverable as delivered today.", "tk_open_link": "Open what it points at", "tk_unlink": "Remove the link", "tk_gone": "(removed)", "tk_done_mark": "Mark as done", "tk_undone_mark": "Mark as not done", "tk_new_linked": "Task with a link...", "dv_mark_delivered": "Mark as delivered today", "dv_unmark_delivered": "Not delivered after all", "dv_mark_approved": "Mark as approved today", "dv_unmark_approved": "Remove the approval", "mgr_open": "Open in Media manager", "mgr_title": "Footage on the drives", "mgr_help": "Offload cards, check out footage to edit on this computer, send the project to DaVinci Resolve and link the exports to the deliverables.", "cost_open_doc": "Open the document", "cost_edit": "Edit this cost", "cost_mark_paid": "Mark as paid", "cost_mark_unpaid": "Mark as not paid", "cost_paid": "Paid", "cost_unpaid": "not paid", "cost_due": "Due", "cost_not_paid_yet": "Not paid yet", "pj_costs_unpaid": "Costs still to pay"});
Object.assign(T.pt, {"pl_help_click": "Clique numa linha para a editar, botão direito para mais. Marque a caixa quando estiver pago.", "pl_mark_paid": "Marcar como pago", "pl_mark_unpaid": "Marcar como não pago", "pl_edit_line": "Editar esta linha", "pl_open_inv": "Abrir a fatura", "pl_dup_line": "Duplicar esta linha", "pl_del_line": "Remover esta linha", "pl_del_line_q": "Remover esta linha de pagamento? As tarefas ligadas a ela ficam, sem a ligação.", "pl_paid_on": "Pago", "tk_add_about": "Adicionar uma tarefa sobre isto", "tk_pay_pre": "Pagamento:", "tk_deliver_pre": "Entregar", "tk_check_pre": "Verificar a fatura de", "tk_edit": "Editar tarefa", "tk_new": "Nova tarefa", "tk_title": "Tarefa", "tk_stage": "Passo", "tk_link_to": "Ligar a", "tk_no_link": "Nada (tarefa livre)", "tk_link_plan": "Linha de pagamento", "tk_link_expense": "Custo", "tk_link_day": "Dia de rodagem", "tk_link_deliv": "Entregável", "tk_link_doc": "Documento", "tk_link_event": "Calendário", "tk_auto_hint_plan": "Marcar a tarefa marca o pagamento como pago, e ao contrário.", "tk_auto_hint_expense": "Marcar a tarefa marca o custo como pago, e ao contrário.", "tk_auto_hint_deliv": "Marcar a tarefa marca o entregável como entregue hoje.", "tk_open_link": "Abrir aquilo a que se refere", "tk_unlink": "Remover a ligação", "tk_gone": "(removido)", "tk_done_mark": "Marcar como feita", "tk_undone_mark": "Marcar como não feita", "tk_new_linked": "Tarefa com ligação...", "dv_mark_delivered": "Marcar como entregue hoje", "dv_unmark_delivered": "Afinal não entregue", "dv_mark_approved": "Marcar como aprovado hoje", "dv_unmark_approved": "Remover a aprovação", "mgr_open": "Abrir no gestor de média", "mgr_title": "Material nos discos", "mgr_help": "Descarregue cartões, leve o material para editar neste computador, envie o projeto para o DaVinci Resolve e ligue as exportações aos entregáveis.", "cost_open_doc": "Abrir o documento", "cost_edit": "Editar este custo", "cost_mark_paid": "Marcar como pago", "cost_mark_unpaid": "Marcar como não pago", "cost_paid": "Pago", "cost_unpaid": "por pagar", "cost_due": "Vence", "cost_not_paid_yet": "Ainda não pago", "pj_costs_unpaid": "Custos por pagar"});
Object.assign(T.fr, {"pl_help_click": "Cliquez sur une ligne pour la modifier, clic droit pour plus. Cochez la case une fois payé.", "pl_mark_paid": "Marquer comme payé", "pl_mark_unpaid": "Marquer comme non payé", "pl_edit_line": "Modifier cette ligne", "pl_open_inv": "Ouvrir la facture", "pl_dup_line": "Dupliquer cette ligne", "pl_del_line": "Supprimer cette ligne", "pl_del_line_q": "Supprimer cette ligne de paiement ? Les tâches liées restent, sans le lien.", "pl_paid_on": "Payé", "tk_add_about": "Ajouter une tâche à ce sujet", "tk_pay_pre": "Paiement :", "tk_deliver_pre": "Livrer", "tk_check_pre": "Vérifier la facture de", "tk_edit": "Modifier la tâche", "tk_new": "Nouvelle tâche", "tk_title": "Tâche", "tk_stage": "Étape", "tk_link_to": "Lier à", "tk_no_link": "Rien (tâche libre)", "tk_link_plan": "Ligne de paiement", "tk_link_expense": "Coût", "tk_link_day": "Jour de tournage", "tk_link_deliv": "Livrable", "tk_link_doc": "Document", "tk_link_event": "Calendrier", "tk_auto_hint_plan": "Cocher la tâche marque le paiement comme payé, et inversement.", "tk_auto_hint_expense": "Cocher la tâche marque le coût comme payé, et inversement.", "tk_auto_hint_deliv": "Cocher la tâche marque le livrable comme livré aujourd'hui.", "tk_open_link": "Ouvrir l'élément lié", "tk_unlink": "Retirer le lien", "tk_gone": "(supprimé)", "tk_done_mark": "Marquer comme faite", "tk_undone_mark": "Marquer comme non faite", "tk_new_linked": "Tâche avec lien...", "dv_mark_delivered": "Marquer comme livré aujourd'hui", "dv_unmark_delivered": "Finalement non livré", "dv_mark_approved": "Marquer comme approuvé aujourd'hui", "dv_unmark_approved": "Retirer l'approbation", "mgr_open": "Ouvrir dans le gestionnaire de médias", "mgr_title": "Rushes sur les disques", "mgr_help": "Déchargez les cartes, empruntez les rushes pour monter sur cet ordinateur, envoyez le projet à DaVinci Resolve et liez les exports aux livrables.", "cost_open_doc": "Ouvrir le document", "cost_edit": "Modifier ce coût", "cost_mark_paid": "Marquer comme payé", "cost_mark_unpaid": "Marquer comme non payé", "cost_paid": "Payé", "cost_unpaid": "à payer", "cost_due": "Échéance", "cost_not_paid_yet": "Pas encore payé", "pj_costs_unpaid": "Coûts restant à payer"});
Object.assign(T.es, {"pl_help_click": "Haga clic en una línea para editarla, clic derecho para más. Marque la casilla cuando esté pagado.", "pl_mark_paid": "Marcar como pagado", "pl_mark_unpaid": "Marcar como no pagado", "pl_edit_line": "Editar esta línea", "pl_open_inv": "Abrir la factura", "pl_dup_line": "Duplicar esta línea", "pl_del_line": "Quitar esta línea", "pl_del_line_q": "¿Quitar esta línea de pago? Las tareas vinculadas se quedan, sin el vínculo.", "pl_paid_on": "Pagado", "tk_add_about": "Añadir una tarea sobre esto", "tk_pay_pre": "Pago:", "tk_deliver_pre": "Entregar", "tk_check_pre": "Revisar la factura de", "tk_edit": "Editar tarea", "tk_new": "Nueva tarea", "tk_title": "Tarea", "tk_stage": "Paso", "tk_link_to": "Vincular a", "tk_no_link": "Nada (tarea libre)", "tk_link_plan": "Línea de pago", "tk_link_expense": "Coste", "tk_link_day": "Día de rodaje", "tk_link_deliv": "Entregable", "tk_link_doc": "Documento", "tk_link_event": "Calendario", "tk_auto_hint_plan": "Marcar la tarea marca el pago como pagado, y al revés.", "tk_auto_hint_expense": "Marcar la tarea marca el coste como pagado, y al revés.", "tk_auto_hint_deliv": "Marcar la tarea marca el entregable como entregado hoy.", "tk_open_link": "Abrir a lo que apunta", "tk_unlink": "Quitar el vínculo", "tk_gone": "(eliminado)", "tk_done_mark": "Marcar como hecha", "tk_undone_mark": "Marcar como no hecha", "tk_new_linked": "Tarea con vínculo...", "dv_mark_delivered": "Marcar como entregado hoy", "dv_unmark_delivered": "Finalmente no entregado", "dv_mark_approved": "Marcar como aprobado hoy", "dv_unmark_approved": "Quitar la aprobación", "mgr_open": "Abrir en el gestor de medios", "mgr_title": "Material en los discos", "mgr_help": "Descargue tarjetas, lleve el material a editar en este ordenador, envíe el proyecto a DaVinci Resolve y vincule las exportaciones a los entregables.", "cost_open_doc": "Abrir el documento", "cost_edit": "Editar este coste", "cost_mark_paid": "Marcar como pagado", "cost_mark_unpaid": "Marcar como no pagado", "cost_paid": "Pagado", "cost_unpaid": "por pagar", "cost_due": "Vence", "cost_not_paid_yet": "Aún no pagado", "pj_costs_unpaid": "Costes por pagar"});
Object.assign(T.en, {"h_plan_paid": "Payment received", "h_plan_unpaid": "Payment back to not paid", "h_expense_paid": "Cost paid", "h_expense_unpaid": "Cost back to not paid", "fin_summary": "Fee, invoices and margin"});
Object.assign(T.pt, {"h_plan_paid": "Pagamento recebido", "h_plan_unpaid": "Pagamento voltou a por pagar", "h_expense_paid": "Custo pago", "h_expense_unpaid": "Custo voltou a por pagar", "fin_summary": "Honorários, faturas e margem"});
Object.assign(T.fr, {"h_plan_paid": "Paiement reçu", "h_plan_unpaid": "Paiement remis à non payé", "h_expense_paid": "Coût payé", "h_expense_unpaid": "Coût remis à non payé", "fin_summary": "Honoraires, factures et marge"});
Object.assign(T.es, {"h_plan_paid": "Pago recibido", "h_plan_unpaid": "Pago vuelto a no pagado", "h_expense_paid": "Coste pagado", "h_expense_unpaid": "Coste vuelto a no pagado", "fin_summary": "Honorarios, facturas y margen"});
Object.assign(T.en, {"tk_auto_hint_day": "Ticking the task marks the shoot day as shot, and the other way round.", "tk_auto_hint_doc": "For an invoice or receipt, ticking the task marks it paid, and the other way round. Other documents are only a pointer.", "tk_auto_hint_event": "Ticking the task marks the calendar event as done, and the other way round.", "dy_mark_shot": "Mark as shot", "dy_unmark_shot": "Not shot after all", "dy_shot": "Shot"});
Object.assign(T.pt, {"tk_auto_hint_day": "Marcar a tarefa marca o dia de rodagem como filmado, e ao contrário.", "tk_auto_hint_doc": "Numa fatura ou recibo, marcar a tarefa marca-o como pago, e ao contrário. Outros documentos são só uma referência.", "tk_auto_hint_event": "Marcar a tarefa marca o evento do calendário como feito, e ao contrário.", "dy_mark_shot": "Marcar como filmado", "dy_unmark_shot": "Afinal não filmado", "dy_shot": "Filmado"});
Object.assign(T.fr, {"tk_auto_hint_day": "Cocher la tâche marque le jour de tournage comme tourné, et inversement.", "tk_auto_hint_doc": "Pour une facture ou un reçu, cocher la tâche le marque comme payé, et inversement. Les autres documents ne sont qu'un renvoi.", "tk_auto_hint_event": "Cocher la tâche marque l'événement du calendrier comme fait, et inversement.", "dy_mark_shot": "Marquer comme tourné", "dy_unmark_shot": "Finalement non tourné", "dy_shot": "Tourné"});
Object.assign(T.es, {"tk_auto_hint_day": "Marcar la tarea marca el día de rodaje como rodado, y al revés.", "tk_auto_hint_doc": "En una factura o recibo, marcar la tarea la marca como pagada, y al revés. Los demás documentos son solo una referencia.", "tk_auto_hint_event": "Marcar la tarea marca el evento del calendario como hecho, y al revés.", "dy_mark_shot": "Marcar como rodado", "dy_unmark_shot": "Finalmente no rodado", "dy_shot": "Rodado"});

Object.assign(T.pt, {procs_declined: "Não aceites", declined_none: "Nenhuma proposta não aceite.", proc_declined: "Proposta não aceite", proc_declined_btn: "Proposta não aceite", proc_declined_why: "Motivo (opcional)", proc_declined_note: "Proposta não aceite", proc_declined_q: "Marcar esta proposta como não aceite? O projeto sai da lista de ativos e a pasta vai para Arquivo, Propostas não aceites. O cliente, a proposta e todos os documentos continuam guardados. Pode reabrir se o cliente voltar."});
Object.assign(T.en, {procs_declined: "Not accepted", declined_none: "No proposals not accepted.", proc_declined: "Proposal not accepted", proc_declined_btn: "Proposal not accepted", proc_declined_why: "Reason (optional)", proc_declined_note: "Proposal not accepted", proc_declined_q: "Mark this proposal as not accepted? The project leaves the active list and its folder goes to Archive, Proposals not accepted. The client, the proposal and every document stay on file. You can reopen it if the client comes back."});
Object.assign(T.fr, {procs_declined: "Non acceptées", declined_none: "Aucune proposition non acceptée.", proc_declined: "Proposition non acceptée", proc_declined_btn: "Proposition non acceptée", proc_declined_why: "Motif (facultatif)", proc_declined_note: "Proposition non acceptée", proc_declined_q: "Marquer cette proposition comme non acceptée ? Le projet quitte la liste des projets actifs et son dossier va dans Archives, Propositions non acceptées. Le client, la proposition et tous les documents restent classés. Vous pouvez la rouvrir si le client revient."});
Object.assign(T.es, {procs_declined: "No aceptadas", declined_none: "Ninguna propuesta no aceptada.", proc_declined: "Propuesta no aceptada", proc_declined_btn: "Propuesta no aceptada", proc_declined_why: "Motivo (opcional)", proc_declined_note: "Propuesta no aceptada", proc_declined_q: "¿Marcar esta propuesta como no aceptada? El proyecto sale de la lista de activos y su carpeta pasa a Archivo, Propuestas no aceptadas. El cliente, la propuesta y todos los documentos siguen guardados. Se puede reabrir si el cliente vuelve."});
Object.assign(T.pt, {op_n_inbox: "{n} à espera na Entrada", q_old_tag: "projeto antigo", q_old_help: "Veio da importação de um projeto antigo. O programa não teve a certeza do que é. Diga o que é e fica arquivado neste projeto."});
Object.assign(T.en, {op_n_inbox: "{n} waiting in the inbox", q_old_tag: "old project", q_old_help: "From an old project import. The program was not sure what this is. Say what it is and it is filed in this project."});
Object.assign(T.fr, {op_n_inbox: "{n} en attente dans la boîte d'entrée", q_old_tag: "ancien projet", q_old_help: "Vient de l'import d'un ancien projet. Le programme n'était pas sûr de ce que c'est. Dites ce que c'est et il est classé dans ce projet."});
Object.assign(T.es, {op_n_inbox: "{n} esperando en la Entrada", q_old_tag: "proyecto antiguo", q_old_help: "Viene de la importación de un proyecto antiguo. El programa no estaba seguro de qué es. Diga qué es y se archiva en este proyecto."});
Object.assign(T.pt, {op_delete_orig: "Depois de arquivar, apagar os originais deste computador", op_delete_help: "Só apaga um original quando o arquivo tem uma cópia exatamente igual. Filmagens e ficheiros que não foram importados ficam onde estão. Pastas arrastadas para a janela são cópias e não se apagam.", op_delete_q: "Apagar do computador os ficheiros originais que ficarem arquivados? Cada um só é apagado depois de confirmar que o arquivo tem uma cópia igual. As filmagens não são apagadas.", op_delete_ok: "Importar e apagar originais", op_n_deleted: "{n} original(is) apagado(s)"});
Object.assign(T.en, {op_delete_orig: "After filing, delete the originals from this computer", op_delete_help: "An original is deleted only when the archive holds an identical copy. Footage and files that were not imported stay where they are. Folders dropped on the window are copies and are not deleted.", op_delete_q: "Delete from this computer the original files that end up filed? Each one is deleted only after the archive is confirmed to hold an identical copy. Footage is not deleted.", op_delete_ok: "Import and delete originals", op_n_deleted: "{n} original(s) deleted"});
Object.assign(T.fr, {op_delete_orig: "Après le classement, supprimer les originaux de cet ordinateur", op_delete_help: "Un original n'est supprimé que si l'archive contient une copie identique. Les rushes et les fichiers non importés restent en place. Les dossiers déposés sur la fenêtre sont des copies et ne sont pas supprimés.", op_delete_q: "Supprimer de cet ordinateur les fichiers originaux qui seront classés ? Chacun n'est supprimé qu'après avoir vérifié que l'archive en a une copie identique. Les rushes ne sont pas supprimés.", op_delete_ok: "Importer et supprimer les originaux", op_n_deleted: "{n} original(aux) supprimé(s)"});
Object.assign(T.es, {op_delete_orig: "Tras archivar, borrar los originales de este ordenador", op_delete_help: "Un original solo se borra cuando el archivo tiene una copia idéntica. Las grabaciones y los archivos no importados se quedan donde están. Las carpetas arrastradas a la ventana son copias y no se borran.", op_delete_q: "¿Borrar de este ordenador los archivos originales que queden archivados? Cada uno se borra solo tras comprobar que el archivo tiene una copia idéntica. Las grabaciones no se borran.", op_delete_ok: "Importar y borrar originales", op_n_deleted: "{n} original(es) borrado(s)"});
Object.assign(T.en, {cost_doc_remove: "Remove this invoice from the archive", cost_doc_remove_q: "Remove this invoice from the archive and from the costs of the project? The file moves to the _Removed folder, nothing is deleted.", cost_doc_removed: "Removed. The file is in the _Removed folder.", pl_link_invoice: "Link invoice", pl_unlink_invoice: "Unlink invoice", pl_no_invoice: "No other income invoice in this project to link.", pl_link_help: "Pick the invoice that belongs to this payment. The line then shows it and no second invoice is made.", fee_src_prop: "The fee was taken from the total of proposal {r} when the project was made. Change it here if it is wrong.", fee_src_typed: "The fee was typed when the project was made or edited. Change it here.", fee_invoiced: "Invoiced so far: {v}.", fee_use_invoiced: "Use this amount", ud_help: "{n} file(s) already lie in this project's folder and are not read yet. They are read where they are and filed in the project again. Nothing is copied.", ud_read: "Read the selected files", ud_other: "Add from another place..."});
Object.assign(T.pt, {cost_doc_remove: "Remover esta fatura do arquivo", cost_doc_remove_q: "Remover esta fatura do arquivo e dos custos do projeto? O ficheiro vai para a pasta _Removed, nada é apagado.", cost_doc_removed: "Removida. O ficheiro está na pasta _Removed.", pl_link_invoice: "Ligar fatura", pl_unlink_invoice: "Desligar fatura", pl_no_invoice: "Não há outra fatura de rendimento neste projeto para ligar.", pl_link_help: "Escolha a fatura que pertence a este pagamento. A linha passa a mostrá-la e não se cria uma segunda fatura.", fee_src_prop: "O valor foi tirado do total da proposta {r} quando o projeto foi criado. Altere aqui se estiver errado.", fee_src_typed: "O valor foi escrito ao criar ou editar o projeto. Altere aqui.", fee_invoiced: "Faturado até agora: {v}.", fee_use_invoiced: "Usar este valor", ud_help: "{n} ficheiro(s) já estão na pasta deste projeto e ainda não foram lidos. São lidos onde estão e arquivados de novo no projeto. Nada é copiado.", ud_read: "Ler os ficheiros selecionados", ud_other: "Adicionar de outro local..."});
Object.assign(T.fr, {cost_doc_remove: "Retirer cette facture de l'archive", cost_doc_remove_q: "Retirer cette facture de l'archive et des coûts du projet ? Le fichier va dans le dossier _Removed, rien n'est supprimé.", cost_doc_removed: "Retirée. Le fichier est dans le dossier _Removed.", pl_link_invoice: "Lier la facture", pl_unlink_invoice: "Délier la facture", pl_no_invoice: "Aucune autre facture de revenu dans ce projet à lier.", pl_link_help: "Choisissez la facture de ce paiement. La ligne l'affiche et aucune deuxième facture n'est créée.", fee_src_prop: "Le montant vient du total de la proposition {r} à la création du projet. Modifiez-le ici s'il est faux.", fee_src_typed: "Le montant a été saisi à la création ou à la modification du projet. Modifiez-le ici.", fee_invoiced: "Facturé jusqu'ici : {v}.", fee_use_invoiced: "Utiliser ce montant", ud_help: "{n} fichier(s) sont déjà dans le dossier de ce projet et pas encore lus. Ils sont lus sur place et classés de nouveau dans le projet. Rien n'est copié.", ud_read: "Lire les fichiers choisis", ud_other: "Ajouter depuis un autre endroit..."});
Object.assign(T.es, {cost_doc_remove: "Quitar esta factura del archivo", cost_doc_remove_q: "¿Quitar esta factura del archivo y de los costes del proyecto? El archivo pasa a la carpeta _Removed, no se borra nada.", cost_doc_removed: "Quitada. El archivo está en la carpeta _Removed.", pl_link_invoice: "Vincular factura", pl_unlink_invoice: "Desvincular factura", pl_no_invoice: "No hay otra factura de ingresos en este proyecto para vincular.", pl_link_help: "Elija la factura de este pago. La línea la muestra y no se crea una segunda factura.", fee_src_prop: "El importe viene del total de la propuesta {r} al crear el proyecto. Cámbielo aquí si es incorrecto.", fee_src_typed: "El importe se escribió al crear o editar el proyecto. Cámbielo aquí.", fee_invoiced: "Facturado hasta ahora: {v}.", fee_use_invoiced: "Usar este importe", ud_help: "{n} archivo(s) ya están en la carpeta de este proyecto y aún no se leyeron. Se leen donde están y se archivan de nuevo en el proyecto. No se copia nada.", ud_read: "Leer los archivos elegidos", ud_other: "Añadir desde otro lugar..."});

Object.assign(T.en, {"pf_title": "Files of this project", "pf_loading": "Looking...", "pf_btn": "Files and links", "pf_banner": "{n} paper(s) of this project are not classified yet.", "pf_classify": "Classify", "pf_link_existing": "Link an existing file", "pf_tab_new": "Not classified ({n})", "pf_tab_folder": "In the project folder", "pf_tab_search": "Search the archive", "pf_new_help": "These are already in the archive and tied to this project, but the program could not tell what they are. Choose what each one is and press Apply. Nothing is copied.", "pf_file": "File", "pf_type": "Type", "pf_incomplete": "Amount or supplier missing", "pf_open": "Open", "pf_apply": "Apply to the ticked files", "pf_apply_help": "Tick the files first.", "pf_new_none": "Everything in this project is classified.", "pf_folder_help": "Files found in the folders of this project:", "pf_folder_none": "This project has no folder to look in. Choose one.", "pf_pick": "Choose a folder", "pf_only_unlinked": "Only what is not linked yet", "pf_capped": "Only the first 400 files are shown.", "pf_status": "Status", "pf_st_linked": "Linked to this project", "pf_st_archive": "Already in the archive", "pf_st_other": "another project or none", "pf_st_new": "Not in the archive", "pf_party": "Supplier or client", "pf_amount": "Amount", "pf_link": "Link", "pf_file_it": "File it", "pf_folder_empty": "No files to show in the folder.", "pf_search_ph": "Number, supplier, client, file name", "pf_elsewhere": "Add from elsewhere...", "pf_search_help": "Documents already in the archive are linked, not copied. Use Add from elsewhere only for a file the archive does not have.", "pf_search_none": "Nothing found in the archive.", "pf_in_project": "in another project", "pf_in_archive": "in the archive", "pf_linked": "Linked, nothing was copied.", "pf_filed": "Filed once and linked.", "pf_pick_some": "Tick at least one file.", "pf_classified": "{n} file(s) classified.", "pf_as_doc": "Document of the project", "pf_as_cost": "Cost", "pf_as_income": "Income", "al_unclassified": "{n} paper(s) not classified", "pj_all_invoiced": "The whole fee is invoiced.", "pj_all_paid": "The whole fee is invoiced and received.", "pj_invoice_again": "Make another invoice anyway", "pj_invoice_again_q": "The whole fee is already invoiced. Make another invoice?", "pj_fee_low": "The fee is {f} but {i} is invoiced. The fee is probably wrong.", "pj_fee_fix": "Correct the fee", "pj_fee_clear": "Clear the fee", "fee_src_import": "Read when the old project was imported. Check it.", "cost_remove_title": "Remove this cost", "cost_remove_help": "Unlink keeps the invoice in the archive and only takes it out of this project. Delete moves the file to the _Removed folder.", "cost_unlink": "Unlink from this project", "cost_unlinked": "The invoice is no longer part of this project.", "err_link_not_invoice": "This file is not an invoice. Link it as a document.", "err_link_wrong_kind": "This invoice is the other way round (a cost, not income, or the opposite).", "err_link_not_document": "This is an invoice. Link it as a cost or as income.", "err_path_outside": "That file is not in the folders of this project.", "err_folder_missing": "That folder does not exist."});
Object.assign(T.pt, {"pf_title": "Ficheiros deste projeto", "pf_loading": "A procurar...", "pf_btn": "Ficheiros e ligações", "pf_banner": "{n} documento(s) deste projeto ainda não estão classificados.", "pf_classify": "Classificar", "pf_link_existing": "Ligar um ficheiro existente", "pf_tab_new": "Sem classificar ({n})", "pf_tab_folder": "Na pasta do projeto", "pf_tab_search": "Procurar no arquivo", "pf_new_help": "Estes já estão no arquivo e ligados a este projeto, mas o programa não soube o que são. Escolha o que cada um é e carregue em Aplicar. Nada é copiado.", "pf_file": "Ficheiro", "pf_type": "Tipo", "pf_incomplete": "Falta o valor ou o fornecedor", "pf_open": "Abrir", "pf_apply": "Aplicar aos selecionados", "pf_apply_help": "Selecione primeiro os ficheiros.", "pf_new_none": "Tudo neste projeto está classificado.", "pf_folder_help": "Ficheiros encontrados nas pastas deste projeto:", "pf_folder_none": "Este projeto não tem pasta onde procurar. Escolha uma.", "pf_pick": "Escolher uma pasta", "pf_only_unlinked": "Só o que ainda não está ligado", "pf_capped": "Só se mostram os primeiros 400 ficheiros.", "pf_status": "Estado", "pf_st_linked": "Ligado a este projeto", "pf_st_archive": "Já está no arquivo", "pf_st_other": "outro projeto ou nenhum", "pf_st_new": "Não está no arquivo", "pf_party": "Fornecedor ou cliente", "pf_amount": "Valor", "pf_link": "Ligar", "pf_file_it": "Arquivar", "pf_folder_empty": "Não há ficheiros para mostrar na pasta.", "pf_search_ph": "Número, fornecedor, cliente, nome do ficheiro", "pf_elsewhere": "Adicionar de outro sítio...", "pf_search_help": "Os documentos que já estão no arquivo são ligados, não copiados. Use Adicionar de outro sítio só para um ficheiro que o arquivo não tem.", "pf_search_none": "Nada encontrado no arquivo.", "pf_in_project": "noutro projeto", "pf_in_archive": "no arquivo", "pf_linked": "Ligado, nada foi copiado.", "pf_filed": "Arquivado uma vez e ligado.", "pf_pick_some": "Selecione pelo menos um ficheiro.", "pf_classified": "{n} ficheiro(s) classificado(s).", "pf_as_doc": "Documento do projeto", "pf_as_cost": "Custo", "pf_as_income": "Receita", "al_unclassified": "{n} documento(s) sem classificar", "pj_all_invoiced": "Todo o valor está faturado.", "pj_all_paid": "Todo o valor está faturado e recebido.", "pj_invoice_again": "Fazer outra fatura mesmo assim", "pj_invoice_again_q": "Todo o valor já está faturado. Fazer outra fatura?", "pj_fee_low": "O valor do projeto é {f} mas estão faturados {i}. O valor está provavelmente errado.", "pj_fee_fix": "Corrigir o valor", "pj_fee_clear": "Limpar o valor", "fee_src_import": "Lido ao importar o projeto antigo. Confirme.", "cost_remove_title": "Remover este custo", "cost_remove_help": "Desligar mantém a fatura no arquivo e só a tira deste projeto. Apagar move o ficheiro para a pasta _Removed.", "cost_unlink": "Desligar deste projeto", "cost_unlinked": "A fatura já não faz parte deste projeto.", "err_link_not_invoice": "Este ficheiro não é uma fatura. Ligue-o como documento.", "err_link_wrong_kind": "Esta fatura é do outro tipo (custo em vez de receita, ou o contrário).", "err_link_not_document": "Isto é uma fatura. Ligue-a como custo ou receita.", "err_path_outside": "Esse ficheiro não está nas pastas deste projeto.", "err_folder_missing": "Essa pasta não existe."});
Object.assign(T.fr, {"pf_title": "Fichiers de ce projet", "pf_loading": "Recherche...", "pf_btn": "Fichiers et liens", "pf_banner": "{n} document(s) de ce projet ne sont pas encore classés.", "pf_classify": "Classer", "pf_link_existing": "Lier un fichier existant", "pf_tab_new": "Non classés ({n})", "pf_tab_folder": "Dans le dossier du projet", "pf_tab_search": "Chercher dans l'archive", "pf_new_help": "Ceux-ci sont déjà dans l'archive et liés à ce projet, mais le programme n'a pas su ce que c'est. Choisissez ce que chacun est et appuyez sur Appliquer. Rien n'est copié.", "pf_file": "Fichier", "pf_type": "Type", "pf_incomplete": "Montant ou fournisseur manquant", "pf_open": "Ouvrir", "pf_apply": "Appliquer aux fichiers cochés", "pf_apply_help": "Cochez d'abord les fichiers.", "pf_new_none": "Tout est classé dans ce projet.", "pf_folder_help": "Fichiers trouvés dans les dossiers de ce projet :", "pf_folder_none": "Ce projet n'a pas de dossier où chercher. Choisissez-en un.", "pf_pick": "Choisir un dossier", "pf_only_unlinked": "Seulement ce qui n'est pas encore lié", "pf_capped": "Seuls les 400 premiers fichiers sont affichés.", "pf_status": "État", "pf_st_linked": "Lié à ce projet", "pf_st_archive": "Déjà dans l'archive", "pf_st_other": "un autre projet ou aucun", "pf_st_new": "Pas dans l'archive", "pf_party": "Fournisseur ou client", "pf_amount": "Montant", "pf_link": "Lier", "pf_file_it": "Archiver", "pf_folder_empty": "Aucun fichier à montrer dans le dossier.", "pf_search_ph": "Numéro, fournisseur, client, nom du fichier", "pf_elsewhere": "Ajouter d'ailleurs...", "pf_search_help": "Les documents déjà dans l'archive sont liés, pas copiés. N'utilisez Ajouter d'ailleurs que pour un fichier que l'archive n'a pas.", "pf_search_none": "Rien trouvé dans l'archive.", "pf_in_project": "dans un autre projet", "pf_in_archive": "dans l'archive", "pf_linked": "Lié, rien n'a été copié.", "pf_filed": "Archivé une fois et lié.", "pf_pick_some": "Cochez au moins un fichier.", "pf_classified": "{n} fichier(s) classé(s).", "pf_as_doc": "Document du projet", "pf_as_cost": "Coût", "pf_as_income": "Recette", "al_unclassified": "{n} document(s) non classés", "pj_all_invoiced": "Tout le montant est facturé.", "pj_all_paid": "Tout le montant est facturé et encaissé.", "pj_invoice_again": "Faire une autre facture quand même", "pj_invoice_again_q": "Tout le montant est déjà facturé. Faire une autre facture ?", "pj_fee_low": "Les honoraires sont de {f} mais {i} sont facturés. Les honoraires sont probablement faux.", "pj_fee_fix": "Corriger les honoraires", "pj_fee_clear": "Effacer les honoraires", "fee_src_import": "Lu à l'import de l'ancien projet. À vérifier.", "cost_remove_title": "Retirer ce coût", "cost_remove_help": "Délier garde la facture dans l'archive et la sort seulement de ce projet. Supprimer déplace le fichier dans le dossier _Removed.", "cost_unlink": "Délier de ce projet", "cost_unlinked": "La facture ne fait plus partie de ce projet.", "err_link_not_invoice": "Ce fichier n'est pas une facture. Liez-le comme document.", "err_link_wrong_kind": "Cette facture est de l'autre sens (coût au lieu de recette, ou l'inverse).", "err_link_not_document": "C'est une facture. Liez-la comme coût ou recette.", "err_path_outside": "Ce fichier n'est pas dans les dossiers de ce projet.", "err_folder_missing": "Ce dossier n'existe pas."});
Object.assign(T.es, {"pf_title": "Archivos de este proyecto", "pf_loading": "Buscando...", "pf_btn": "Archivos y enlaces", "pf_banner": "{n} documento(s) de este proyecto aún no están clasificados.", "pf_classify": "Clasificar", "pf_link_existing": "Enlazar un archivo existente", "pf_tab_new": "Sin clasificar ({n})", "pf_tab_folder": "En la carpeta del proyecto", "pf_tab_search": "Buscar en el archivo", "pf_new_help": "Estos ya están en el archivo y enlazados a este proyecto, pero el programa no supo qué son. Elija qué es cada uno y pulse Aplicar. No se copia nada.", "pf_file": "Archivo", "pf_type": "Tipo", "pf_incomplete": "Falta el importe o el proveedor", "pf_open": "Abrir", "pf_apply": "Aplicar a los marcados", "pf_apply_help": "Marque primero los archivos.", "pf_new_none": "Todo en este proyecto está clasificado.", "pf_folder_help": "Archivos encontrados en las carpetas de este proyecto:", "pf_folder_none": "Este proyecto no tiene carpeta donde buscar. Elija una.", "pf_pick": "Elegir una carpeta", "pf_only_unlinked": "Solo lo que aún no está enlazado", "pf_capped": "Solo se muestran los primeros 400 archivos.", "pf_status": "Estado", "pf_st_linked": "Enlazado a este proyecto", "pf_st_archive": "Ya está en el archivo", "pf_st_other": "otro proyecto o ninguno", "pf_st_new": "No está en el archivo", "pf_party": "Proveedor o cliente", "pf_amount": "Importe", "pf_link": "Enlazar", "pf_file_it": "Archivar", "pf_folder_empty": "No hay archivos que mostrar en la carpeta.", "pf_search_ph": "Número, proveedor, cliente, nombre del archivo", "pf_elsewhere": "Añadir desde otro sitio...", "pf_search_help": "Los documentos que ya están en el archivo se enlazan, no se copian. Use Añadir desde otro sitio solo para un archivo que el archivo no tiene.", "pf_search_none": "No se encontró nada en el archivo.", "pf_in_project": "en otro proyecto", "pf_in_archive": "en el archivo", "pf_linked": "Enlazado, no se copió nada.", "pf_filed": "Archivado una vez y enlazado.", "pf_pick_some": "Marque al menos un archivo.", "pf_classified": "{n} archivo(s) clasificado(s).", "pf_as_doc": "Documento del proyecto", "pf_as_cost": "Coste", "pf_as_income": "Ingreso", "al_unclassified": "{n} documento(s) sin clasificar", "pj_all_invoiced": "Todo el importe está facturado.", "pj_all_paid": "Todo el importe está facturado y cobrado.", "pj_invoice_again": "Hacer otra factura de todos modos", "pj_invoice_again_q": "Todo el importe ya está facturado. ¿Hacer otra factura?", "pj_fee_low": "Los honorarios son {f} pero hay {i} facturados. Los honorarios probablemente están mal.", "pj_fee_fix": "Corregir los honorarios", "pj_fee_clear": "Borrar los honorarios", "fee_src_import": "Leído al importar el proyecto antiguo. Compruébelo.", "cost_remove_title": "Quitar este coste", "cost_remove_help": "Desvincular deja la factura en el archivo y solo la saca de este proyecto. Borrar mueve el archivo a la carpeta _Removed.", "cost_unlink": "Desvincular de este proyecto", "cost_unlinked": "La factura ya no forma parte de este proyecto.", "err_link_not_invoice": "Este archivo no es una factura. Enlácelo como documento.", "err_link_wrong_kind": "Esta factura es del otro tipo (coste en vez de ingreso, o al revés).", "err_link_not_document": "Esto es una factura. Enlácela como coste o ingreso.", "err_path_outside": "Ese archivo no está en las carpetas de este proyecto.", "err_folder_missing": "Esa carpeta no existe."});
Object.assign(T.en, {pf_task_btn: "Link an existing file to this task"});
Object.assign(T.pt, {pf_task_btn: "Ligar um ficheiro existente a esta tarefa"});
Object.assign(T.fr, {pf_task_btn: "Lier un fichier existant à cette tâche"});
Object.assign(T.es, {pf_task_btn: "Vincular un archivo existente a esta tarea"});
Object.assign(T.en, {fx_missing: "no {c} rate known: counted as typed", fx_note: "Amounts in other currencies are converted to {c} with the ECB rate of the document date.", fx_note_approx: "Some amounts use the nearest rate known (offline). They are corrected when the rate can be fetched.", fx_note_missing: "{n} amount(s) have no exchange rate yet (offline): they are counted as typed. Connect to the internet and open the project again."});
Object.assign(T.pt, {fx_missing: "sem taxa de {c}: contado como escrito", fx_note: "Os valores noutras moedas são convertidos para {c} com a taxa do BCE da data do documento.", fx_note_approx: "Alguns valores usam a taxa conhecida mais próxima (sem ligação). Corrigem-se quando a taxa puder ser obtida.", fx_note_missing: "{n} valor(es) ainda sem taxa de câmbio (sem ligação): contados como escritos. Ligue-se à internet e abra o projeto de novo."});
Object.assign(T.fr, {fx_missing: "aucun taux {c} connu : compté tel quel", fx_note: "Les montants dans d'autres devises sont convertis en {c} au taux de la BCE du jour du document.", fx_note_approx: "Certains montants utilisent le taux connu le plus proche (hors ligne). Ils se corrigent dès que le taux peut être obtenu.", fx_note_missing: "{n} montant(s) sans taux de change (hors ligne) : comptés tels quels. Connectez-vous et rouvrez le projet."});
Object.assign(T.es, {fx_missing: "sin tasa de {c}: contado como escrito", fx_note: "Los importes en otras monedas se convierten a {c} con la tasa del BCE de la fecha del documento.", fx_note_approx: "Algunos importes usan la tasa conocida más cercana (sin conexión). Se corrigen cuando se pueda obtener la tasa.", fx_note_missing: "{n} importe(s) sin tipo de cambio (sin conexión): contados como escritos. Conéctese a internet y abra el proyecto de nuevo."});

Object.assign(T.en, {sx_leads: "Leads", sx_lead_new: "New lead", sx_lead_show_open: "Open", sx_lead_show_all: "All", sx_lead_show_won: "Won", sx_lead_show_lost: "Lost", sx_lead_company: "Company", sx_lead_contact: "Contact person", sx_lead_lang: "Language", sx_lead_email: "Email", sx_lead_phone: "Phone", sx_lead_market: "Market", sx_lead_source: "Where it came from", sx_lead_source_ph: "visual audit, referral, event", sx_lead_status: "Status", sx_lead_last: "Last contact", sx_lead_next: "Next follow-up", sx_lead_value: "Expected value", sx_ls_new: "New", sx_ls_contacted: "Contacted", sx_ls_replied: "Replied", sx_ls_meeting: "Meeting", sx_ls_proposal: "Proposal sent", sx_ls_won: "Won", sx_ls_lost: "Lost", sx_days_ago: "{n} days ago", sx_due: "due", sx_leads_empty: "No leads yet. Add each company you write to, with the date of the email, and the program reminds you when to follow up.", sx_leads_help: "A lead is a company you are prospecting. Logging an email sets the next follow-up (7 days by default, changeable in Crew and gear). A lead linked to a proposal turns Won when the proposal is accepted.", sx_lead_draft: "Draft a follow-up", sx_lead_make_proposal: "Make a proposal", sx_lead_open_project: "Open the project", sx_lead_del_q: "Delete this lead and its log?", sx_lead_log: "Contact log", sx_lead_log_kind: "What happened", sx_lead_log_text: "Details", sx_lead_log_follow: "Follow up in (days)", sx_lead_log_add: "Add to the log", sx_lk_email: "Email sent", sx_lk_call: "Call", sx_lk_meeting: "Meeting", sx_lk_reply: "They replied", sx_lk_note: "Note", sx_lk_status: "Status", sx_to: "To", sx_subject: "Subject", sx_message: "Message", sx_open_mail: "Open in my mail app", sx_copy: "Copy", sx_copied: "Copied.", sx_sent_it: "I sent it", sx_back: "Back", sx_cash: "Cash", sx_overdue: "Overdue", sx_to_receive: "To receive", sx_next_in: "Coming in (6 months)", sx_next_out: "Going out (6 months)", sx_cash_in: "In", sx_cash_out: "Out", sx_cash_note: "Unpaid invoices count on their due date, payment plan lines on their date, retainers on their billing day. Overdue amounts sit in the first month.", sx_receivables: "Invoices not paid", sx_receivables_empty: "Nothing waiting for payment.", sx_not_due: "not due yet", sx_reminders_sent: "{n} reminder(s) sent", sx_remind: "Reminder", sx_mark_paid: "Mark paid", sx_level: "Reminder level", sx_retainers: "Retainers and recurring billing", sx_rec_new: "New retainer", sx_rec_edit: "Edit retainer", sx_rec_due: "To invoice now", sx_rec_done: "Already invoiced", sx_rec_empty: "No retainers. Add a client you bill every month, quarter or year and the program tells you when each invoice is due to be made.", sx_rec_label: "What it is for", sx_rec_label_ph: "Monthly content", sx_rec_day: "Billing day (1 to 28)", sx_rec_start: "First period", sx_rec_end: "Ends (optional)", sx_rec_active: "Active", sx_rec_last: "last invoiced", sx_rec_off: "(off)", sx_rec_del_q: "Delete this retainer?", sx_every: "Every", sx_every_monthly: "Month", sx_every_quarterly: "Quarter", sx_every_yearly: "Year", sx_stmt: "Bank statement", sx_stmt_pick: "Choose a CSV file", sx_stmt_help: "Export your account movements as CSV from your bank and choose the file. Each credit is matched to an unpaid invoice you issued, each debit to an unpaid cost invoice, by the invoice number in the text or by an exact amount. Nothing is changed until you confirm.", sx_stmt_text: "Description", sx_stmt_invoice: "Invoice", sx_stmt_none: "no match", sx_stmt_apply: "Mark the ticked invoices as paid", sx_stmt_done: "{n} invoice(s) marked as paid.", sx_how_number: "invoice number and amount agree", sx_how_number_amount_differs: "invoice number found, the amount differs: check it", sx_how_amount: "same amount, only one invoice", sx_profit: "Profit", sx_profit_help: "Income and costs of the documents dated in the year, in euros (other currencies at the rate of the document date). Time and mileage use the rates set in Crew and gear.", sx_p_by_client: "By client", sx_p_by_type: "By type of project", sx_p_projects: "Projects", sx_p_hours: "Hours", sx_p_net: "After time and mileage", sx_p_per_hour: "Per hour", sx_p_empty: "No income or costs dated in this year.", sx_rates: "Rates and reminders", sx_hourly: "Your hourly rate", sx_km: "Rate per km", sx_followup_days: "Days until a follow-up", sx_payment_days: "Payment terms (days)", sx_rates_help: "The hourly rate turns the hours you log on a project into a cost, so the margin shows what the job paid per hour. The km rate values the trips. Payment terms give each invoice its due date.", sx_crew: "Crew", sx_crew_new: "New crew member", sx_crew_edit: "Edit crew member", sx_crew_empty: "No crew saved. The people you hire often go here, and fill the call sheet by themselves.", sx_crew_kit: "Brings (kit)", sx_name: "Name", sx_role: "Role", sx_day_rate: "Day rate", sx_gear: "Gear", sx_gear_new: "New gear item", sx_gear_edit: "Edit gear item", sx_gear_empty: "No gear saved. Group items in kits (Interview kit, Drone kit) and give a project a kit: the call sheet lists it.", sx_gear_kit: "Kit", sx_qty: "Quantity", sx_no_kit: "No kit", sx_del_q: "Delete this?", sx_templates: "Project templates", sx_tpl_new: "New template", sx_tpl_edit: "Edit template", sx_tpl_empty: "No templates yet. Save a finished project as a template, or write one here.", sx_tpl_help: "A template sets the type of project, the payment plan, the deliverables, the starting tasks and the crew in one click. It never overwrites what a project already has.", sx_tpl_counts: "{p} payments, {d} deliverables, {t} tasks, {c} crew", sx_tpl_plan: "Payment plan (one line each: label | percent | signing, date, shoot or delivery)", sx_tpl_deliv: "Deliverables (name | revision rounds)", sx_tpl_tasks: "Starting tasks (stage | task)", sx_tpl_crew: "Crew (name | role)", sx_tpl_form_help: "Stages: proposta, confirmado, preproducao, rodagem, posproducao, entrega, pagamento. Leave the stage empty for the current one.", sx_tpl_use: "Template", sx_tpl_use_none: "No template", sx_tpl_apply: "Apply a template to this project", sx_tpl_apply_btn: "Apply", sx_tpl_none_yet: "No templates yet. Save this project as one below.", sx_tpl_save_as: "Save this project as a template", sx_tpl_name_ph: "Hotel film", sx_tpl_save_btn: "Save template", sx_tpl_card_help: "Only what the project has is applied: nothing is overwritten and nothing is added twice.", sx_tpl_applied: "Template applied: {d} deliverables, {t} tasks.", sx_acceptance: "Acceptance", sx_accepted: "Accepted", sx_expired: "Validity ended", sx_waiting: "Waiting for the client", sx_valid_until: "Proposal valid until", sx_valid_save: "Save the date", sx_accept: "The client accepted", sx_accepted_toast: "Accepted. The project is now Confirmed.", sx_unaccept: "Undo the acceptance", sx_unaccept_q: "Remove the acceptance date? The stage stays where it is.", sx_make_agreement: "Make the agreement", sx_make_release: "Make a release form", sx_plan_50: "Payment plan 50 / 50", sx_plan_30: "Payment plan 30 / 40 / 30", sx_signed: "Signed", sx_unsigned: "No signed copy", sx_mark_signed: "Signed copy received", sx_unmark_signed: "Undo", sx_accept_help: "Accepting confirms the project, writes the date and marks the linked lead as won. Tick each document when the signed copy is back, so you always know which ones are still missing.", sx_time: "Time", sx_hours: "Hours", sx_time_kind: "What", sx_time_kind_ph: "edit, grade, shoot", sx_time_add: "Add hours", sx_time_empty: "No hours logged. Note the hours of editing, grading and meetings and the margin shows what the job really paid per hour.", sx_time_value: "{h} h at {r} an hour = {v}. Shown in the margin after time.", sx_time_no_rate: "Set your hourly rate in Crew and gear to count the time in the margin.", sx_margin_net: "Margin after time and mileage", sx_trips: "Mileage", sx_trip_from: "From", sx_trip_to: "To", sx_trip_round: "Round trip", sx_trip_add: "Add trip", sx_trips_empty: "No trips for this project.", sx_trips_value: "{k} km at {r} per km = {v}. The yearly list is in Taxes.", sx_link: "link", sx_dv_sent_today: "Sent today", sx_dv_approved_today: "Approved today", sx_dv_sent_to: "Sent to (email or name)", sx_dv_sent_to_l: "Sent to", sx_dv_link: "Download link", sx_dv_all_done: "Every deliverable is approved. Move the project to Payment?", al_followup: "{n} lead follow-up(s) due", al_proposal: "Proposal validity is ending", err_hours: "Enter the hours as a number from 0.1 to 24.", err_km: "Enter the distance in km as a positive number.", err_statement: "That file does not look like a bank statement with a date and an amount in each line."});
Object.assign(T.pt, {sx_leads: "Contactos", sx_lead_new: "Novo contacto", sx_lead_show_open: "Em aberto", sx_lead_show_all: "Todos", sx_lead_show_won: "Ganhos", sx_lead_show_lost: "Perdidos", sx_lead_company: "Empresa", sx_lead_contact: "Pessoa de contacto", sx_lead_lang: "Idioma", sx_lead_email: "Email", sx_lead_phone: "Telefone", sx_lead_market: "Mercado", sx_lead_source: "Origem", sx_lead_source_ph: "auditoria visual, recomendação, evento", sx_lead_status: "Estado", sx_lead_last: "Último contacto", sx_lead_next: "Próximo seguimento", sx_lead_value: "Valor previsto", sx_ls_new: "Novo", sx_ls_contacted: "Contactado", sx_ls_replied: "Respondeu", sx_ls_meeting: "Reunião", sx_ls_proposal: "Proposta enviada", sx_ls_won: "Ganho", sx_ls_lost: "Perdido", sx_days_ago: "há {n} dias", sx_due: "a tratar", sx_leads_empty: "Ainda sem contactos. Junte cada empresa a quem escreve, com a data do email, e o programa lembra-o de quando insistir.", sx_leads_help: "Um contacto é uma empresa que está a prospetar. Registar um email define o próximo seguimento (7 dias por defeito, alterável em Equipa e material). Um contacto ligado a uma proposta passa a Ganho quando a proposta é aceite.", sx_lead_draft: "Escrever um seguimento", sx_lead_make_proposal: "Fazer uma proposta", sx_lead_open_project: "Abrir o projeto", sx_lead_del_q: "Apagar este contacto e o seu registo?", sx_lead_log: "Registo de contactos", sx_lead_log_kind: "O que aconteceu", sx_lead_log_text: "Detalhes", sx_lead_log_follow: "Seguir em (dias)", sx_lead_log_add: "Juntar ao registo", sx_lk_email: "Email enviado", sx_lk_call: "Chamada", sx_lk_meeting: "Reunião", sx_lk_reply: "Responderam", sx_lk_note: "Nota", sx_lk_status: "Estado", sx_to: "Para", sx_subject: "Assunto", sx_message: "Mensagem", sx_open_mail: "Abrir no meu email", sx_copy: "Copiar", sx_copied: "Copiado.", sx_sent_it: "Já enviei", sx_back: "Voltar", sx_cash: "Tesouraria", sx_overdue: "Em atraso", sx_to_receive: "A receber", sx_next_in: "A entrar (6 meses)", sx_next_out: "A sair (6 meses)", sx_cash_in: "Entradas", sx_cash_out: "Saídas", sx_cash_note: "As faturas por pagar contam na data de vencimento, as linhas do plano na sua data, as avenças no dia de faturação. O que está em atraso fica no primeiro mês.", sx_receivables: "Faturas por pagar", sx_receivables_empty: "Nada à espera de pagamento.", sx_not_due: "ainda não vence", sx_reminders_sent: "{n} lembrete(s) enviado(s)", sx_remind: "Lembrete", sx_mark_paid: "Marcar paga", sx_level: "Nível do lembrete", sx_retainers: "Avenças e faturação recorrente", sx_rec_new: "Nova avença", sx_rec_edit: "Editar avença", sx_rec_due: "A faturar agora", sx_rec_done: "Já faturado", sx_rec_empty: "Sem avenças. Junte um cliente que fatura todos os meses, trimestres ou anos e o programa avisa quando cada fatura deve ser feita.", sx_rec_label: "Para quê", sx_rec_label_ph: "Conteúdo mensal", sx_rec_day: "Dia de faturação (1 a 28)", sx_rec_start: "Primeiro período", sx_rec_end: "Termina (opcional)", sx_rec_active: "Ativa", sx_rec_last: "última faturada", sx_rec_off: "(desligada)", sx_rec_del_q: "Apagar esta avença?", sx_every: "Todos os", sx_every_monthly: "Mês", sx_every_quarterly: "Trimestre", sx_every_yearly: "Ano", sx_stmt: "Extrato bancário", sx_stmt_pick: "Escolher um ficheiro CSV", sx_stmt_help: "Exporte os movimentos da conta em CSV no seu banco e escolha o ficheiro. Cada crédito é associado a uma fatura emitida por pagar, cada débito a uma fatura de custo por pagar, pelo número da fatura no texto ou por valor exato. Nada muda até confirmar.", sx_stmt_text: "Descrição", sx_stmt_invoice: "Fatura", sx_stmt_none: "sem correspondência", sx_stmt_apply: "Marcar as faturas selecionadas como pagas", sx_stmt_done: "{n} fatura(s) marcada(s) como paga(s).", sx_how_number: "número e valor da fatura coincidem", sx_how_number_amount_differs: "número da fatura encontrado, o valor difere: confirme", sx_how_amount: "mesmo valor, só uma fatura", sx_profit: "Resultado", sx_profit_help: "Receitas e custos dos documentos datados no ano, em euros (outras moedas à taxa da data do documento). O tempo e as deslocações usam as taxas definidas em Equipa e material.", sx_p_by_client: "Por cliente", sx_p_by_type: "Por tipo de projeto", sx_p_projects: "Projetos", sx_p_hours: "Horas", sx_p_net: "Depois de tempo e deslocações", sx_p_per_hour: "Por hora", sx_p_empty: "Sem receitas nem custos datados neste ano.", sx_rates: "Tarifas e lembretes", sx_hourly: "A sua tarifa horária", sx_km: "Tarifa por km", sx_followup_days: "Dias até ao seguimento", sx_payment_days: "Prazo de pagamento (dias)", sx_rates_help: "A tarifa horária transforma as horas registadas num projeto em custo, e a margem mostra quanto o trabalho rendeu por hora. A tarifa por km valoriza as deslocações. O prazo de pagamento dá a cada fatura a sua data de vencimento.", sx_crew: "Equipa", sx_crew_new: "Novo elemento", sx_crew_edit: "Editar elemento", sx_crew_empty: "Sem equipa guardada. As pessoas que contrata com frequência ficam aqui e preenchem a folha de chamada.", sx_crew_kit: "Traz (material)", sx_name: "Nome", sx_role: "Função", sx_day_rate: "Valor por dia", sx_gear: "Material", sx_gear_new: "Novo equipamento", sx_gear_edit: "Editar equipamento", sx_gear_empty: "Sem material guardado. Agrupe os itens em kits (Kit entrevista, Kit drone) e dê um kit ao projeto: a folha de chamada lista-o.", sx_gear_kit: "Kit", sx_qty: "Quantidade", sx_no_kit: "Sem kit", sx_del_q: "Apagar isto?", sx_templates: "Modelos de projeto", sx_tpl_new: "Novo modelo", sx_tpl_edit: "Editar modelo", sx_tpl_empty: "Ainda sem modelos. Guarde um projeto concluído como modelo, ou escreva um aqui.", sx_tpl_help: "Um modelo define o tipo de projeto, o plano de pagamentos, os entregáveis, as tarefas iniciais e a equipa num clique. Nunca substitui o que o projeto já tem.", sx_tpl_counts: "{p} pagamentos, {d} entregáveis, {t} tarefas, {c} equipa", sx_tpl_plan: "Plano de pagamentos (uma linha cada: nome | percentagem | signing, date, shoot ou delivery)", sx_tpl_deliv: "Entregáveis (nome | rondas de revisão)", sx_tpl_tasks: "Tarefas iniciais (fase | tarefa)", sx_tpl_crew: "Equipa (nome | função)", sx_tpl_form_help: "Fases: proposta, confirmado, preproducao, rodagem, posproducao, entrega, pagamento. Deixe a fase vazia para usar a atual.", sx_tpl_use: "Modelo", sx_tpl_use_none: "Sem modelo", sx_tpl_apply: "Aplicar um modelo a este projeto", sx_tpl_apply_btn: "Aplicar", sx_tpl_none_yet: "Ainda sem modelos. Guarde este projeto como modelo abaixo.", sx_tpl_save_as: "Guardar este projeto como modelo", sx_tpl_name_ph: "Filme de hotel", sx_tpl_save_btn: "Guardar modelo", sx_tpl_card_help: "Só se aplica o que o projeto tem: nada é substituído e nada é acrescentado duas vezes.", sx_tpl_applied: "Modelo aplicado: {d} entregáveis, {t} tarefas.", sx_acceptance: "Aceitação", sx_accepted: "Aceite", sx_expired: "Validade terminada", sx_waiting: "À espera do cliente", sx_valid_until: "Proposta válida até", sx_valid_save: "Guardar a data", sx_accept: "O cliente aceitou", sx_accepted_toast: "Aceite. O projeto passou a Confirmado.", sx_unaccept: "Anular a aceitação", sx_unaccept_q: "Remover a data de aceitação? A fase fica onde está.", sx_make_agreement: "Fazer o contrato", sx_make_release: "Fazer uma autorização de imagem", sx_plan_50: "Plano de pagamento 50 / 50", sx_plan_30: "Plano de pagamento 30 / 40 / 30", sx_signed: "Assinado", sx_unsigned: "Sem cópia assinada", sx_mark_signed: "Cópia assinada recebida", sx_unmark_signed: "Anular", sx_accept_help: "Aceitar confirma o projeto, regista a data e marca o contacto ligado como ganho. Marque cada documento quando a cópia assinada voltar, para saber sempre quais faltam.", sx_time: "Tempo", sx_hours: "Horas", sx_time_kind: "O quê", sx_time_kind_ph: "edição, cor, rodagem", sx_time_add: "Juntar horas", sx_time_empty: "Sem horas registadas. Anote as horas de edição, cor e reuniões e a margem mostra quanto o trabalho rendeu realmente por hora.", sx_time_value: "{h} h a {r} por hora = {v}. Aparece na margem depois do tempo.", sx_time_no_rate: "Defina a sua tarifa horária em Equipa e material para contar o tempo na margem.", sx_margin_net: "Margem depois de tempo e deslocações", sx_trips: "Deslocações", sx_trip_from: "De", sx_trip_to: "Para", sx_trip_round: "Ida e volta", sx_trip_add: "Juntar deslocação", sx_trips_empty: "Sem deslocações neste projeto.", sx_trips_value: "{k} km a {r} por km = {v}. A lista do ano está em Impostos.", sx_link: "ligação", sx_dv_sent_today: "Enviado hoje", sx_dv_approved_today: "Aprovado hoje", sx_dv_sent_to: "Enviado para (email ou nome)", sx_dv_sent_to_l: "Enviado para", sx_dv_link: "Ligação de descarga", sx_dv_all_done: "Todos os entregáveis estão aprovados. Passar o projeto a Pagamento?", al_followup: "{n} seguimento(s) de contactos a fazer", al_proposal: "A validade da proposta está a terminar", err_hours: "Indique as horas como número entre 0,1 e 24.", err_km: "Indique a distância em km como número positivo.", err_statement: "Este ficheiro não parece um extrato com data e valor em cada linha."});
Object.assign(T.fr, {sx_leads: "Prospects", sx_lead_new: "Nouveau prospect", sx_lead_show_open: "Ouverts", sx_lead_show_all: "Tous", sx_lead_show_won: "Gagnés", sx_lead_show_lost: "Perdus", sx_lead_company: "Entreprise", sx_lead_contact: "Personne de contact", sx_lead_lang: "Langue", sx_lead_email: "Email", sx_lead_phone: "Téléphone", sx_lead_market: "Marché", sx_lead_source: "Origine", sx_lead_source_ph: "audit visuel, recommandation, événement", sx_lead_status: "Statut", sx_lead_last: "Dernier contact", sx_lead_next: "Prochaine relance", sx_lead_value: "Valeur prévue", sx_ls_new: "Nouveau", sx_ls_contacted: "Contacté", sx_ls_replied: "A répondu", sx_ls_meeting: "Rendez-vous", sx_ls_proposal: "Proposition envoyée", sx_ls_won: "Gagné", sx_ls_lost: "Perdu", sx_days_ago: "il y a {n} jours", sx_due: "à faire", sx_leads_empty: "Aucun prospect pour l'instant. Ajoutez chaque entreprise à qui vous écrivez, avec la date de l'email, et le programme vous rappelle quand relancer.", sx_leads_help: "Un prospect est une entreprise que vous démarchez. Noter un email fixe la prochaine relance (7 jours par défaut, modifiable dans Équipe et matériel). Un prospect lié à une proposition passe à Gagné quand la proposition est acceptée.", sx_lead_draft: "Rédiger une relance", sx_lead_make_proposal: "Faire une proposition", sx_lead_open_project: "Ouvrir le projet", sx_lead_del_q: "Supprimer ce prospect et son journal ?", sx_lead_log: "Journal des contacts", sx_lead_log_kind: "Ce qui s'est passé", sx_lead_log_text: "Détails", sx_lead_log_follow: "Relancer dans (jours)", sx_lead_log_add: "Ajouter au journal", sx_lk_email: "Email envoyé", sx_lk_call: "Appel", sx_lk_meeting: "Rendez-vous", sx_lk_reply: "Ils ont répondu", sx_lk_note: "Note", sx_lk_status: "Statut", sx_to: "À", sx_subject: "Objet", sx_message: "Message", sx_open_mail: "Ouvrir dans ma messagerie", sx_copy: "Copier", sx_copied: "Copié.", sx_sent_it: "Je l'ai envoyé", sx_back: "Retour", sx_cash: "Trésorerie", sx_overdue: "En retard", sx_to_receive: "À recevoir", sx_next_in: "À encaisser (6 mois)", sx_next_out: "À payer (6 mois)", sx_cash_in: "Entrées", sx_cash_out: "Sorties", sx_cash_note: "Les factures impayées comptent à leur échéance, les lignes du plan à leur date, les abonnements à leur jour de facturation. Le retard figure dans le premier mois.", sx_receivables: "Factures impayées", sx_receivables_empty: "Rien n'attend de paiement.", sx_not_due: "pas encore échue", sx_reminders_sent: "{n} rappel(s) envoyé(s)", sx_remind: "Rappel", sx_mark_paid: "Marquer payée", sx_level: "Niveau du rappel", sx_retainers: "Abonnements et facturation récurrente", sx_rec_new: "Nouvel abonnement", sx_rec_edit: "Modifier l'abonnement", sx_rec_due: "À facturer maintenant", sx_rec_done: "Déjà facturé", sx_rec_empty: "Aucun abonnement. Ajoutez un client que vous facturez chaque mois, trimestre ou année et le programme indique quand chaque facture est à faire.", sx_rec_label: "Pour quoi", sx_rec_label_ph: "Contenu mensuel", sx_rec_day: "Jour de facturation (1 à 28)", sx_rec_start: "Première période", sx_rec_end: "Fin (facultatif)", sx_rec_active: "Actif", sx_rec_last: "dernière facturée", sx_rec_off: "(désactivé)", sx_rec_del_q: "Supprimer cet abonnement ?", sx_every: "Chaque", sx_every_monthly: "Mois", sx_every_quarterly: "Trimestre", sx_every_yearly: "Année", sx_stmt: "Relevé bancaire", sx_stmt_pick: "Choisir un fichier CSV", sx_stmt_help: "Exportez les mouvements du compte en CSV depuis votre banque et choisissez le fichier. Chaque crédit est associé à une facture émise impayée, chaque débit à une facture de coût impayée, par le numéro dans le texte ou par montant exact. Rien ne change avant votre confirmation.", sx_stmt_text: "Libellé", sx_stmt_invoice: "Facture", sx_stmt_none: "aucune correspondance", sx_stmt_apply: "Marquer les factures cochées comme payées", sx_stmt_done: "{n} facture(s) marquée(s) comme payée(s).", sx_how_number: "numéro et montant concordent", sx_how_number_amount_differs: "numéro trouvé, le montant diffère : vérifiez", sx_how_amount: "même montant, une seule facture", sx_profit: "Résultat", sx_profit_help: "Revenus et coûts des documents datés de l'année, en euros (autres devises au taux de la date du document). Le temps et les déplacements utilisent les taux réglés dans Équipe et matériel.", sx_p_by_client: "Par client", sx_p_by_type: "Par type de projet", sx_p_projects: "Projets", sx_p_hours: "Heures", sx_p_net: "Après temps et trajets", sx_p_per_hour: "Par heure", sx_p_empty: "Aucun revenu ni coût daté de cette année.", sx_rates: "Tarifs et rappels", sx_hourly: "Votre tarif horaire", sx_km: "Tarif par km", sx_followup_days: "Jours avant la relance", sx_payment_days: "Délai de paiement (jours)", sx_rates_help: "Le tarif horaire transforme les heures notées sur un projet en coût, et la marge montre ce que le travail a rapporté par heure. Le tarif au km valorise les trajets. Le délai de paiement donne à chaque facture son échéance.", sx_crew: "Équipe", sx_crew_new: "Nouveau membre", sx_crew_edit: "Modifier le membre", sx_crew_empty: "Aucune équipe enregistrée. Les personnes que vous engagez souvent sont ici et remplissent la feuille de service.", sx_crew_kit: "Apporte (matériel)", sx_name: "Nom", sx_role: "Fonction", sx_day_rate: "Tarif journalier", sx_gear: "Matériel", sx_gear_new: "Nouveau matériel", sx_gear_edit: "Modifier le matériel", sx_gear_empty: "Aucun matériel enregistré. Groupez les éléments en kits (Kit interview, Kit drone) et donnez un kit au projet : la feuille de service le liste.", sx_gear_kit: "Kit", sx_qty: "Quantité", sx_no_kit: "Sans kit", sx_del_q: "Supprimer ceci ?", sx_templates: "Modèles de projet", sx_tpl_new: "Nouveau modèle", sx_tpl_edit: "Modifier le modèle", sx_tpl_empty: "Aucun modèle. Enregistrez un projet terminé comme modèle, ou écrivez-en un ici.", sx_tpl_help: "Un modèle fixe le type de projet, le plan de paiement, les livrables, les tâches de départ et l'équipe en un clic. Il n'écrase jamais ce que le projet a déjà.", sx_tpl_counts: "{p} paiements, {d} livrables, {t} tâches, {c} équipe", sx_tpl_plan: "Plan de paiement (une ligne chacune : nom | pourcentage | signing, date, shoot ou delivery)", sx_tpl_deliv: "Livrables (nom | tours de révision)", sx_tpl_tasks: "Tâches de départ (étape | tâche)", sx_tpl_crew: "Équipe (nom | fonction)", sx_tpl_form_help: "Étapes : proposta, confirmado, preproducao, rodagem, posproducao, entrega, pagamento. Laissez vide pour l'étape en cours.", sx_tpl_use: "Modèle", sx_tpl_use_none: "Sans modèle", sx_tpl_apply: "Appliquer un modèle à ce projet", sx_tpl_apply_btn: "Appliquer", sx_tpl_none_yet: "Aucun modèle. Enregistrez ce projet comme modèle ci-dessous.", sx_tpl_save_as: "Enregistrer ce projet comme modèle", sx_tpl_name_ph: "Film d'hôtel", sx_tpl_save_btn: "Enregistrer le modèle", sx_tpl_card_help: "Seul ce qui manque est appliqué : rien n'est écrasé et rien n'est ajouté deux fois.", sx_tpl_applied: "Modèle appliqué : {d} livrables, {t} tâches.", sx_acceptance: "Acceptation", sx_accepted: "Acceptée", sx_expired: "Validité terminée", sx_waiting: "En attente du client", sx_valid_until: "Proposition valable jusqu'au", sx_valid_save: "Enregistrer la date", sx_accept: "Le client a accepté", sx_accepted_toast: "Acceptée. Le projet est maintenant Confirmé.", sx_unaccept: "Annuler l'acceptation", sx_unaccept_q: "Retirer la date d'acceptation ? L'étape reste où elle est.", sx_make_agreement: "Faire le contrat", sx_make_release: "Faire une autorisation de droit à l'image", sx_plan_50: "Plan de paiement 50 / 50", sx_plan_30: "Plan de paiement 30 / 40 / 30", sx_signed: "Signé", sx_unsigned: "Sans copie signée", sx_mark_signed: "Copie signée reçue", sx_unmark_signed: "Annuler", sx_accept_help: "Accepter confirme le projet, note la date et marque le prospect lié comme gagné. Cochez chaque document quand la copie signée revient, pour savoir toujours lesquels manquent.", sx_time: "Temps", sx_hours: "Heures", sx_time_kind: "Quoi", sx_time_kind_ph: "montage, étalonnage, tournage", sx_time_add: "Ajouter des heures", sx_time_empty: "Aucune heure notée. Notez les heures de montage, d'étalonnage et de réunion et la marge montre ce que le travail a vraiment rapporté par heure.", sx_time_value: "{h} h à {r} l'heure = {v}. Visible dans la marge après temps.", sx_time_no_rate: "Réglez votre tarif horaire dans Équipe et matériel pour compter le temps dans la marge.", sx_margin_net: "Marge après temps et trajets", sx_trips: "Trajets", sx_trip_from: "De", sx_trip_to: "À", sx_trip_round: "Aller-retour", sx_trip_add: "Ajouter un trajet", sx_trips_empty: "Aucun trajet pour ce projet.", sx_trips_value: "{k} km à {r} par km = {v}. La liste de l'année est dans Impôts.", sx_link: "lien", sx_dv_sent_today: "Envoyé aujourd'hui", sx_dv_approved_today: "Approuvé aujourd'hui", sx_dv_sent_to: "Envoyé à (email ou nom)", sx_dv_sent_to_l: "Envoyé à", sx_dv_link: "Lien de téléchargement", sx_dv_all_done: "Tous les livrables sont approuvés. Passer le projet à Paiement ?", al_followup: "{n} relance(s) de prospects à faire", al_proposal: "La validité de la proposition se termine", err_hours: "Indiquez les heures en nombre de 0,1 à 24.", err_km: "Indiquez la distance en km en nombre positif.", err_statement: "Ce fichier ne ressemble pas à un relevé avec une date et un montant sur chaque ligne."});
Object.assign(T.es, {sx_leads: "Contactos", sx_lead_new: "Nuevo contacto", sx_lead_show_open: "Abiertos", sx_lead_show_all: "Todos", sx_lead_show_won: "Ganados", sx_lead_show_lost: "Perdidos", sx_lead_company: "Empresa", sx_lead_contact: "Persona de contacto", sx_lead_lang: "Idioma", sx_lead_email: "Email", sx_lead_phone: "Teléfono", sx_lead_market: "Mercado", sx_lead_source: "Origen", sx_lead_source_ph: "auditoría visual, recomendación, evento", sx_lead_status: "Estado", sx_lead_last: "Último contacto", sx_lead_next: "Próximo seguimiento", sx_lead_value: "Valor previsto", sx_ls_new: "Nuevo", sx_ls_contacted: "Contactado", sx_ls_replied: "Respondió", sx_ls_meeting: "Reunión", sx_ls_proposal: "Propuesta enviada", sx_ls_won: "Ganado", sx_ls_lost: "Perdido", sx_days_ago: "hace {n} días", sx_due: "pendiente", sx_leads_empty: "Aún no hay contactos. Añada cada empresa a la que escribe, con la fecha del email, y el programa le recuerda cuándo insistir.", sx_leads_help: "Un contacto es una empresa que está prospectando. Registrar un email fija el próximo seguimiento (7 días por defecto, modificable en Equipo y material). Un contacto ligado a una propuesta pasa a Ganado cuando se acepta.", sx_lead_draft: "Redactar un seguimiento", sx_lead_make_proposal: "Hacer una propuesta", sx_lead_open_project: "Abrir el proyecto", sx_lead_del_q: "¿Borrar este contacto y su registro?", sx_lead_log: "Registro de contactos", sx_lead_log_kind: "Qué pasó", sx_lead_log_text: "Detalles", sx_lead_log_follow: "Seguir en (días)", sx_lead_log_add: "Añadir al registro", sx_lk_email: "Email enviado", sx_lk_call: "Llamada", sx_lk_meeting: "Reunión", sx_lk_reply: "Respondieron", sx_lk_note: "Nota", sx_lk_status: "Estado", sx_to: "Para", sx_subject: "Asunto", sx_message: "Mensaje", sx_open_mail: "Abrir en mi correo", sx_copy: "Copiar", sx_copied: "Copiado.", sx_sent_it: "Ya lo envié", sx_back: "Volver", sx_cash: "Tesorería", sx_overdue: "Vencido", sx_to_receive: "Por cobrar", sx_next_in: "Por entrar (6 meses)", sx_next_out: "Por salir (6 meses)", sx_cash_in: "Entradas", sx_cash_out: "Salidas", sx_cash_note: "Las facturas sin pagar cuentan en su vencimiento, las líneas del plan en su fecha, las igualas en su día de facturación. Lo vencido va en el primer mes.", sx_receivables: "Facturas sin pagar", sx_receivables_empty: "Nada espera pago.", sx_not_due: "aún no vence", sx_reminders_sent: "{n} recordatorio(s) enviado(s)", sx_remind: "Recordatorio", sx_mark_paid: "Marcar pagada", sx_level: "Nivel del recordatorio", sx_retainers: "Igualas y facturación recurrente", sx_rec_new: "Nueva iguala", sx_rec_edit: "Editar iguala", sx_rec_due: "Por facturar ahora", sx_rec_done: "Ya facturado", sx_rec_empty: "Sin igualas. Añada un cliente al que factura cada mes, trimestre o año y el programa avisa cuándo toca cada factura.", sx_rec_label: "Para qué", sx_rec_label_ph: "Contenido mensual", sx_rec_day: "Día de facturación (1 a 28)", sx_rec_start: "Primer periodo", sx_rec_end: "Termina (opcional)", sx_rec_active: "Activa", sx_rec_last: "última facturada", sx_rec_off: "(apagada)", sx_rec_del_q: "¿Borrar esta iguala?", sx_every: "Cada", sx_every_monthly: "Mes", sx_every_quarterly: "Trimestre", sx_every_yearly: "Año", sx_stmt: "Extracto bancario", sx_stmt_pick: "Elegir un archivo CSV", sx_stmt_help: "Exporte los movimientos de la cuenta en CSV desde su banco y elija el archivo. Cada abono se asocia a una factura emitida sin pagar, cada cargo a una factura de coste sin pagar, por el número en el texto o por importe exacto. Nada cambia hasta que confirme.", sx_stmt_text: "Descripción", sx_stmt_invoice: "Factura", sx_stmt_none: "sin coincidencia", sx_stmt_apply: "Marcar las facturas marcadas como pagadas", sx_stmt_done: "{n} factura(s) marcada(s) como pagada(s).", sx_how_number: "número e importe coinciden", sx_how_number_amount_differs: "número encontrado, el importe difiere: compruebe", sx_how_amount: "mismo importe, una sola factura", sx_profit: "Resultado", sx_profit_help: "Ingresos y costes de los documentos fechados en el año, en euros (otras monedas a la tasa de la fecha del documento). El tiempo y los desplazamientos usan las tarifas fijadas en Equipo y material.", sx_p_by_client: "Por cliente", sx_p_by_type: "Por tipo de proyecto", sx_p_projects: "Proyectos", sx_p_hours: "Horas", sx_p_net: "Tras tiempo y desplazamientos", sx_p_per_hour: "Por hora", sx_p_empty: "Sin ingresos ni costes fechados este año.", sx_rates: "Tarifas y recordatorios", sx_hourly: "Su tarifa por hora", sx_km: "Tarifa por km", sx_followup_days: "Días hasta el seguimiento", sx_payment_days: "Plazo de pago (días)", sx_rates_help: "La tarifa por hora convierte las horas anotadas en un proyecto en coste, y el margen muestra lo que dejó el trabajo por hora. La tarifa por km valora los desplazamientos. El plazo de pago da a cada factura su vencimiento.", sx_crew: "Equipo", sx_crew_new: "Nuevo miembro", sx_crew_edit: "Editar miembro", sx_crew_empty: "Sin equipo guardado. Las personas que contrata a menudo van aquí y rellenan la hoja de llamada.", sx_crew_kit: "Trae (material)", sx_name: "Nombre", sx_role: "Función", sx_day_rate: "Tarifa diaria", sx_gear: "Material", sx_gear_new: "Nuevo equipo", sx_gear_edit: "Editar equipo", sx_gear_empty: "Sin material guardado. Agrupe los elementos en kits (Kit entrevista, Kit dron) y dé un kit al proyecto: la hoja de llamada lo lista.", sx_gear_kit: "Kit", sx_qty: "Cantidad", sx_no_kit: "Sin kit", sx_del_q: "¿Borrar esto?", sx_templates: "Plantillas de proyecto", sx_tpl_new: "Nueva plantilla", sx_tpl_edit: "Editar plantilla", sx_tpl_empty: "Aún sin plantillas. Guarde un proyecto terminado como plantilla, o escriba una aquí.", sx_tpl_help: "Una plantilla fija el tipo de proyecto, el plan de pagos, los entregables, las tareas iniciales y el equipo en un clic. Nunca sobrescribe lo que el proyecto ya tiene.", sx_tpl_counts: "{p} pagos, {d} entregables, {t} tareas, {c} equipo", sx_tpl_plan: "Plan de pagos (una línea cada uno: nombre | porcentaje | signing, date, shoot o delivery)", sx_tpl_deliv: "Entregables (nombre | rondas de revisión)", sx_tpl_tasks: "Tareas iniciales (fase | tarea)", sx_tpl_crew: "Equipo (nombre | función)", sx_tpl_form_help: "Fases: proposta, confirmado, preproducao, rodagem, posproducao, entrega, pagamento. Déjela vacía para la actual.", sx_tpl_use: "Plantilla", sx_tpl_use_none: "Sin plantilla", sx_tpl_apply: "Aplicar una plantilla a este proyecto", sx_tpl_apply_btn: "Aplicar", sx_tpl_none_yet: "Aún sin plantillas. Guarde este proyecto como plantilla abajo.", sx_tpl_save_as: "Guardar este proyecto como plantilla", sx_tpl_name_ph: "Película de hotel", sx_tpl_save_btn: "Guardar plantilla", sx_tpl_card_help: "Solo se aplica lo que falta: nada se sobrescribe y nada se añade dos veces.", sx_tpl_applied: "Plantilla aplicada: {d} entregables, {t} tareas.", sx_acceptance: "Aceptación", sx_accepted: "Aceptada", sx_expired: "Validez terminada", sx_waiting: "Esperando al cliente", sx_valid_until: "Propuesta válida hasta", sx_valid_save: "Guardar la fecha", sx_accept: "El cliente aceptó", sx_accepted_toast: "Aceptada. El proyecto pasa a Confirmado.", sx_unaccept: "Anular la aceptación", sx_unaccept_q: "¿Quitar la fecha de aceptación? La fase se queda donde está.", sx_make_agreement: "Hacer el contrato", sx_make_release: "Hacer una autorización de imagen", sx_plan_50: "Plan de pago 50 / 50", sx_plan_30: "Plan de pago 30 / 40 / 30", sx_signed: "Firmado", sx_unsigned: "Sin copia firmada", sx_mark_signed: "Copia firmada recibida", sx_unmark_signed: "Anular", sx_accept_help: "Aceptar confirma el proyecto, anota la fecha y marca el contacto ligado como ganado. Marque cada documento cuando vuelva la copia firmada, para saber siempre cuáles faltan.", sx_time: "Tiempo", sx_hours: "Horas", sx_time_kind: "Qué", sx_time_kind_ph: "edición, color, rodaje", sx_time_add: "Añadir horas", sx_time_empty: "Sin horas anotadas. Anote las horas de edición, color y reuniones y el margen muestra lo que el trabajo dejó realmente por hora.", sx_time_value: "{h} h a {r} por hora = {v}. Aparece en el margen tras el tiempo.", sx_time_no_rate: "Fije su tarifa por hora en Equipo y material para contar el tiempo en el margen.", sx_margin_net: "Margen tras tiempo y desplazamientos", sx_trips: "Desplazamientos", sx_trip_from: "Desde", sx_trip_to: "Hasta", sx_trip_round: "Ida y vuelta", sx_trip_add: "Añadir desplazamiento", sx_trips_empty: "Sin desplazamientos en este proyecto.", sx_trips_value: "{k} km a {r} por km = {v}. La lista del año está en Impuestos.", sx_link: "enlace", sx_dv_sent_today: "Enviado hoy", sx_dv_approved_today: "Aprobado hoy", sx_dv_sent_to: "Enviado a (email o nombre)", sx_dv_sent_to_l: "Enviado a", sx_dv_link: "Enlace de descarga", sx_dv_all_done: "Todos los entregables están aprobados. ¿Pasar el proyecto a Pago?", al_followup: "{n} seguimiento(s) de contactos pendientes", al_proposal: "La validez de la propuesta termina", err_hours: "Indique las horas como número de 0,1 a 24.", err_km: "Indique la distancia en km como número positivo.", err_statement: "Este archivo no parece un extracto con fecha e importe en cada línea."});

Object.assign(T.en, {sx_waiting_on: "Waiting on others", sx_w_proposal: "Proposal without an answer", sx_w_signature: "Signed copy not back", sx_w_approval: "Waiting for approval", sx_w_invoice: "Invoice late", sx_w_none: "Nobody is keeping you waiting.", sx_auto_bk_open: "Automatic backup settings", sx_auto_bk_on: "Automatic backup of data and archive database: {x}.", sx_auto_bk_off: "The automatic backup is off. Turn it on in Settings > Storage.", sx_auto_bk_daily: "every day", sx_auto_bk_weekly: "every week"});
Object.assign(T.pt, {sx_waiting_on: "À espera de outros", sx_w_proposal: "Proposta sem resposta", sx_w_signature: "Cópia assinada por devolver", sx_w_approval: "À espera de aprovação", sx_w_invoice: "Fatura em atraso", sx_w_none: "Ninguém o está a fazer esperar.", sx_auto_bk_open: "Definições da cópia automática", sx_auto_bk_on: "Cópia automática dos dados e da base de dados do arquivo: {x}.", sx_auto_bk_off: "A cópia automática está desligada. Ligue-a em Definições > Armazenamento.", sx_auto_bk_daily: "todos os dias", sx_auto_bk_weekly: "todas as semanas"});
Object.assign(T.fr, {sx_waiting_on: "En attente des autres", sx_w_proposal: "Proposition sans réponse", sx_w_signature: "Copie signée non revenue", sx_w_approval: "En attente d'approbation", sx_w_invoice: "Facture en retard", sx_w_none: "Personne ne vous fait attendre.", sx_auto_bk_open: "Réglages de la sauvegarde automatique", sx_auto_bk_on: "Sauvegarde automatique des données et de la base de l'archive : {x}.", sx_auto_bk_off: "La sauvegarde automatique est désactivée. Activez-la dans Réglages > Stockage.", sx_auto_bk_daily: "chaque jour", sx_auto_bk_weekly: "chaque semaine"});
Object.assign(T.es, {sx_waiting_on: "Esperando a otros", sx_w_proposal: "Propuesta sin respuesta", sx_w_signature: "Copia firmada sin devolver", sx_w_approval: "Esperando aprobación", sx_w_invoice: "Factura vencida", sx_w_none: "Nadie le hace esperar.", sx_auto_bk_open: "Ajustes de la copia automática", sx_auto_bk_on: "Copia automática de datos y base de datos del archivo: {x}.", sx_auto_bk_off: "La copia automática está desactivada. Actívela en Ajustes > Almacenamiento.", sx_auto_bk_daily: "cada día", sx_auto_bk_weekly: "cada semana"});
Object.assign(T.en, {"dm_edit": "Edit details", "dm_classify": "Change classification", "dm_move": "Move to another project", "dm_unlink": "Take out of this project (keep in archive)", "dm_unlinked": "Taken out of the project", "dm_dup": "Remove as duplicate", "dm_remove": "Remove from archive", "dm_dup_q": "Remove this document as a duplicate? The file moves to the removed folder and can be restored with Undo.", "dm_bulk_q": "Remove {n} documents from the archive? The files move to the removed folder and can be restored with Undo.", "dm_removed_n": "{n} removed", "dm_bulk_remove": "Remove selected", "dm_bulk_move": "Move selected to another project", "dm_moved": "Moved", "dm_moved_n": "{n} moved", "dm_no_other": "There is no other project.", "dm_move_help": "The file is renamed and moved into the folder of the chosen project."});
Object.assign(T.pt, {"dm_edit": "Editar dados", "dm_classify": "Mudar a classificação", "dm_move": "Mover para outro projeto", "dm_unlink": "Tirar deste projeto (manter no arquivo)", "dm_unlinked": "Retirado do projeto", "dm_dup": "Remover como duplicado", "dm_remove": "Remover do arquivo", "dm_dup_q": "Remover este documento como duplicado? O ficheiro vai para a pasta de removidos e pode ser restaurado com Anular.", "dm_bulk_q": "Remover {n} documentos do arquivo? Os ficheiros vão para a pasta de removidos e podem ser restaurados com Anular.", "dm_removed_n": "{n} removidos", "dm_bulk_remove": "Remover selecionados", "dm_bulk_move": "Mover selecionados para outro projeto", "dm_moved": "Movido", "dm_moved_n": "{n} movidos", "dm_no_other": "Não há outro projeto.", "dm_move_help": "O ficheiro é renomeado e movido para a pasta do projeto escolhido."});
Object.assign(T.fr, {"dm_edit": "Modifier les données", "dm_classify": "Changer la classification", "dm_move": "Déplacer vers un autre projet", "dm_unlink": "Sortir de ce projet (garder dans l'archive)", "dm_unlinked": "Sorti du projet", "dm_dup": "Supprimer comme doublon", "dm_remove": "Supprimer de l'archive", "dm_dup_q": "Supprimer ce document comme doublon ? Le fichier va dans le dossier des supprimés et peut être rétabli avec Annuler.", "dm_bulk_q": "Supprimer {n} documents de l'archive ? Les fichiers vont dans le dossier des supprimés et peuvent être rétablis avec Annuler.", "dm_removed_n": "{n} supprimés", "dm_bulk_remove": "Supprimer la sélection", "dm_bulk_move": "Déplacer la sélection vers un autre projet", "dm_moved": "Déplacé", "dm_moved_n": "{n} déplacés", "dm_no_other": "Il n'y a pas d'autre projet.", "dm_move_help": "Le fichier est renommé et déplacé dans le dossier du projet choisi."});
Object.assign(T.es, {"dm_edit": "Editar datos", "dm_classify": "Cambiar la clasificación", "dm_move": "Mover a otro proyecto", "dm_unlink": "Sacar de este proyecto (mantener en el archivo)", "dm_unlinked": "Sacado del proyecto", "dm_dup": "Eliminar como duplicado", "dm_remove": "Eliminar del archivo", "dm_dup_q": "¿Eliminar este documento como duplicado? El archivo va a la carpeta de eliminados y se puede restaurar con Deshacer.", "dm_bulk_q": "¿Eliminar {n} documentos del archivo? Los archivos van a la carpeta de eliminados y se pueden restaurar con Deshacer.", "dm_removed_n": "{n} eliminados", "dm_bulk_remove": "Eliminar seleccionados", "dm_bulk_move": "Mover seleccionados a otro proyecto", "dm_moved": "Movido", "dm_moved_n": "{n} movidos", "dm_no_other": "No hay otro proyecto.", "dm_move_help": "El archivo se renombra y se mueve a la carpeta del proyecto elegido."});
Object.assign(T.en, {"dm_full": "Change what it is / edit everything", "dm_full_help": "Everything the Inbox can set. Choosing another kind files the same document again as that kind, keeps its links to payment plans, tasks and receipts, and moves the old record to the removed folder.", "dm_is": "This document is", "dm_m_cost": "A cost invoice (we received it)", "dm_m_income": "An income invoice (we issued it)", "dm_m_payment": "A payment proof", "dm_m_project": "A document of a project", "dm_m_party": "A document of a supplier, client or person", "dm_dir": "Direction", "dm_dir_out": "We paid", "dm_dir_in": "We were paid", "dm_role": "Belongs to", "dm_role_supplier": "A supplier", "dm_role_client": "A client", "dm_role_person": "A person"});
Object.assign(T.pt, {"dm_full": "Mudar o que é / editar tudo", "dm_full_help": "Tudo o que a Entrada pode definir. Escolher outro tipo arquiva o mesmo documento de novo como esse tipo, mantém as ligações a planos de pagamento, tarefas e recibos, e move o registo antigo para a pasta de removidos.", "dm_is": "Este documento é", "dm_m_cost": "Uma fatura de custo (recebida)", "dm_m_income": "Uma fatura de proveito (emitida por nós)", "dm_m_payment": "Um comprovativo de pagamento", "dm_m_project": "Um documento de um projeto", "dm_m_party": "Um documento de um fornecedor, cliente ou pessoa", "dm_dir": "Sentido", "dm_dir_out": "Pagámos", "dm_dir_in": "Recebemos", "dm_role": "Pertence a", "dm_role_supplier": "Um fornecedor", "dm_role_client": "Um cliente", "dm_role_person": "Uma pessoa"});
Object.assign(T.fr, {"dm_full": "Changer sa nature / tout modifier", "dm_full_help": "Tout ce que la Réception peut définir. Choisir un autre type reclasse le même document comme tel, garde ses liens avec les plans de paiement, tâches et reçus, et déplace l'ancienne fiche dans le dossier des supprimés.", "dm_is": "Ce document est", "dm_m_cost": "Une facture de charge (reçue)", "dm_m_income": "Une facture de produit (émise par nous)", "dm_m_payment": "Une preuve de paiement", "dm_m_project": "Un document d'un projet", "dm_m_party": "Un document d'un fournisseur, client ou personne", "dm_dir": "Sens", "dm_dir_out": "Nous avons payé", "dm_dir_in": "Nous avons été payés", "dm_role": "Appartient à", "dm_role_supplier": "Un fournisseur", "dm_role_client": "Un client", "dm_role_person": "Une personne"});
Object.assign(T.es, {"dm_full": "Cambiar lo que es / editar todo", "dm_full_help": "Todo lo que puede definir la Entrada. Elegir otro tipo archiva el mismo documento de nuevo como ese tipo, conserva sus vínculos con planes de pago, tareas y recibos, y mueve el registro antiguo a la carpeta de eliminados.", "dm_is": "Este documento es", "dm_m_cost": "Una factura de gasto (recibida)", "dm_m_income": "Una factura de ingreso (emitida por nosotros)", "dm_m_payment": "Un justificante de pago", "dm_m_project": "Un documento de un proyecto", "dm_m_party": "Un documento de un proveedor, cliente o persona", "dm_dir": "Sentido", "dm_dir_out": "Pagamos", "dm_dir_in": "Nos pagaron", "dm_role": "Pertenece a", "dm_role_supplier": "Un proveedor", "dm_role_client": "Un cliente", "dm_role_person": "Una persona"});
Object.assign(T.en, {dm_more: "More actions"});
Object.assign(T.pt, {dm_more: "Mais ações"});
Object.assign(T.fr, {dm_more: "Plus d'actions"});
Object.assign(T.es, {dm_more: "Más acciones"});
Object.assign(T.en, {"rm_list": "Removed documents", "rm_title": "Removed documents", "rm_help": "Nothing is deleted. The files wait in the removed folder and come back to their place when you restore them.", "rm_when": "Removed", "rm_restore": "Restore", "rm_restore_sel": "Restore selected", "rm_none": "Nothing has been removed.", "rm_restored_n": "{n} restored"});
Object.assign(T.pt, {"rm_list": "Documentos removidos", "rm_title": "Documentos removidos", "rm_help": "Nada é apagado. Os ficheiros esperam na pasta de removidos e voltam ao seu lugar quando os restaura.", "rm_when": "Removido", "rm_restore": "Restaurar", "rm_restore_sel": "Restaurar selecionados", "rm_none": "Nada foi removido.", "rm_restored_n": "{n} restaurados"});
Object.assign(T.fr, {"rm_list": "Documents supprimés", "rm_title": "Documents supprimés", "rm_help": "Rien n'est effacé. Les fichiers attendent dans le dossier des supprimés et reprennent leur place quand vous les rétablissez.", "rm_when": "Supprimé", "rm_restore": "Rétablir", "rm_restore_sel": "Rétablir la sélection", "rm_none": "Rien n'a été supprimé.", "rm_restored_n": "{n} rétablis"});
Object.assign(T.es, {"rm_list": "Documentos eliminados", "rm_title": "Documentos eliminados", "rm_help": "No se borra nada. Los archivos esperan en la carpeta de eliminados y vuelven a su sitio al restaurarlos.", "rm_when": "Eliminado", "rm_restore": "Restaurar", "rm_restore_sel": "Restaurar seleccionados", "rm_none": "No se ha eliminado nada.", "rm_restored_n": "{n} restaurados"});
Object.assign(T.en, {"dm_edit": "Edit, classify and read", "dm_read_again": "Read the file again", "dm_read_done": "{n} field(s) filled from the file. Check them and save.", "dm_read_none": "The file gave nothing new to fill in.", "dm_all_docs": "All documents", "dm_all_kinds": "All kinds", "dm_all_help": "Every paper, cost, income invoice and payment proof of this project, whatever its stage. Right-click any line to edit, classify, move or remove it.", "dm_k_doc": "Document", "dm_k_cost": "Cost", "dm_k_income": "Income", "dm_k_payment": "Payment proof", "stage_no_required": "This stage has no required documents. The papers filed here are listed below.", "dm_nl_cost": "Supplier (who invoiced us)", "dm_nl_income": "Client (who we invoiced)", "dm_nl_payment": "Paid to or received from", "dm_nl_project": "Issuer or party", "dm_nl_party": "Name", "dm_company_cost": "Billed to (our company)", "dm_company_income": "Issued by (our company)", "err_read_failed": "The file could not be read."});
Object.assign(T.pt, {"dm_edit": "Editar, classificar e ler", "dm_read_again": "Ler o ficheiro outra vez", "dm_read_done": "{n} campo(s) preenchidos a partir do ficheiro. Confirme e guarde.", "dm_read_none": "O ficheiro não deu nada de novo para preencher.", "dm_all_docs": "Todos os documentos", "dm_all_kinds": "Todos os tipos", "dm_all_help": "Todos os papéis, custos, faturas de proveito e comprovativos deste projeto, seja qual for a etapa. Clique com o botão direito numa linha para editar, classificar, mover ou remover.", "dm_k_doc": "Documento", "dm_k_cost": "Custo", "dm_k_income": "Proveito", "dm_k_payment": "Comprovativo", "stage_no_required": "Esta etapa não tem documentos obrigatórios. Os papéis arquivados aqui estão listados abaixo.", "dm_nl_cost": "Fornecedor (quem nos faturou)", "dm_nl_income": "Cliente (a quem faturámos)", "dm_nl_payment": "Pago a ou recebido de", "dm_nl_project": "Emitente ou parte", "dm_nl_party": "Nome", "dm_company_cost": "Faturado a (a nossa empresa)", "dm_company_income": "Emitida por (a nossa empresa)", "err_read_failed": "Não foi possível ler o ficheiro."});
Object.assign(T.fr, {"dm_edit": "Modifier, classer et lire", "dm_read_again": "Relire le fichier", "dm_read_done": "{n} champ(s) remplis depuis le fichier. Vérifiez et enregistrez.", "dm_read_none": "Le fichier n'a rien donné de nouveau.", "dm_all_docs": "Tous les documents", "dm_all_kinds": "Tous les types", "dm_all_help": "Tous les papiers, charges, factures de produit et preuves de paiement de ce projet, quelle que soit l'étape. Clic droit sur une ligne pour modifier, classer, déplacer ou supprimer.", "dm_k_doc": "Document", "dm_k_cost": "Charge", "dm_k_income": "Produit", "dm_k_payment": "Preuve de paiement", "stage_no_required": "Cette étape n'a pas de documents obligatoires. Les papiers classés ici sont listés ci-dessous.", "dm_nl_cost": "Fournisseur (qui nous a facturé)", "dm_nl_income": "Client (que nous avons facturé)", "dm_nl_payment": "Payé à ou reçu de", "dm_nl_project": "Émetteur ou partie", "dm_nl_party": "Nom", "dm_company_cost": "Facturé à (notre société)", "dm_company_income": "Émise par (notre société)", "err_read_failed": "Le fichier n'a pas pu être lu."});
Object.assign(T.es, {"dm_edit": "Editar, clasificar y leer", "dm_read_again": "Leer el archivo otra vez", "dm_read_done": "{n} campo(s) rellenados desde el archivo. Revise y guarde.", "dm_read_none": "El archivo no dio nada nuevo para rellenar.", "dm_all_docs": "Todos los documentos", "dm_all_kinds": "Todos los tipos", "dm_all_help": "Todos los papeles, gastos, facturas de ingreso y justificantes de este proyecto, sea cual sea la etapa. Clic derecho en una línea para editar, clasificar, mover o eliminar.", "dm_k_doc": "Documento", "dm_k_cost": "Gasto", "dm_k_income": "Ingreso", "dm_k_payment": "Justificante", "stage_no_required": "Esta etapa no tiene documentos obligatorios. Los papeles archivados aquí se listan abajo.", "dm_nl_cost": "Proveedor (quien nos facturó)", "dm_nl_income": "Cliente (a quien facturamos)", "dm_nl_payment": "Pagado a o recibido de", "dm_nl_project": "Emisor o parte", "dm_nl_party": "Nombre", "dm_company_cost": "Facturado a (nuestra empresa)", "dm_company_income": "Emitida por (nuestra empresa)", "err_read_failed": "No se pudo leer el archivo."});
Object.assign(T.en, {"cal_add_task": "Add a task", "cal_add_tax": "Add a tax deadline"});
Object.assign(T.pt, {"cal_add_task": "Adicionar uma tarefa", "cal_add_tax": "Adicionar um prazo fiscal"});
Object.assign(T.fr, {"cal_add_task": "Ajouter une tâche", "cal_add_tax": "Ajouter une échéance fiscale"});
Object.assign(T.es, {"cal_add_task": "Añadir una tarea", "cal_add_tax": "Añadir un plazo fiscal"});
Object.assign(T.en, {"inv_more": "Export and import"});
Object.assign(T.pt, {"inv_more": "Exportar e importar"});
Object.assign(T.fr, {"inv_more": "Exporter et importer"});
Object.assign(T.es, {"inv_more": "Exportar e importar"});
Object.assign(T.en, {"am_computer": "A file from this computer"});
Object.assign(T.pt, {"am_computer": "Um ficheiro deste computador"});
Object.assign(T.fr, {"am_computer": "Un fichier de cet ordinateur"});
Object.assign(T.es, {"am_computer": "Un archivo de este ordenador"});
Object.assign(T.en, {"rm_purge": "Delete for good", "rm_purge_sel": "Delete selected for good", "rm_purge_q": "Delete {n} file(s) for good? This cannot be undone.", "rm_purged_n": "{n} deleted for good.", "rm_empty": "Empty the removed list", "rm_empty_q": "Delete all {n} for good? This cannot be undone.", "rm_inbox_title": "Discarded from the inbox", "rm_inbox_help": "Files thrown away from the inbox. Open one to look, bring it back to the inbox, or delete it for good.", "rm_inbox_back": "Back to the inbox", "rm_inbox_back_done": "Back in the inbox.", "err_nodoc": "That document does not exist."});
Object.assign(T.pt, {"rm_purge": "Apagar para sempre", "rm_purge_sel": "Apagar os escolhidos para sempre", "rm_purge_q": "Apagar {n} ficheiro(s) para sempre? Não se pode desfazer.", "rm_purged_n": "{n} apagado(s) para sempre.", "rm_empty": "Esvaziar a lista de removidos", "rm_empty_q": "Apagar os {n} para sempre? Não se pode desfazer.", "rm_inbox_title": "Descartados da entrada", "rm_inbox_help": "Ficheiros deitados fora da entrada. Abra um para ver, volte a pô-lo na entrada ou apague-o para sempre.", "rm_inbox_back": "Voltar à entrada", "rm_inbox_back_done": "De volta à entrada.", "err_nodoc": "Esse documento não existe."});
Object.assign(T.fr, {"rm_purge": "Supprimer définitivement", "rm_purge_sel": "Supprimer la sélection définitivement", "rm_purge_q": "Supprimer {n} fichier(s) définitivement ? Impossible d'annuler.", "rm_purged_n": "{n} supprimé(s) définitivement.", "rm_empty": "Vider la liste des supprimés", "rm_empty_q": "Supprimer les {n} définitivement ? Impossible d'annuler.", "rm_inbox_title": "Écartés de la boîte d'entrée", "rm_inbox_help": "Fichiers jetés depuis la boîte d'entrée. Ouvrez-en un, remettez-le dans la boîte ou supprimez-le définitivement.", "rm_inbox_back": "Remettre dans la boîte", "rm_inbox_back_done": "De retour dans la boîte.", "err_nodoc": "Ce document n'existe pas."});
Object.assign(T.es, {"rm_purge": "Borrar para siempre", "rm_purge_sel": "Borrar los elegidos para siempre", "rm_purge_q": "¿Borrar {n} archivo(s) para siempre? No se puede deshacer.", "rm_purged_n": "{n} borrado(s) para siempre.", "rm_empty": "Vaciar la lista de eliminados", "rm_empty_q": "¿Borrar los {n} para siempre? No se puede deshacer.", "rm_inbox_title": "Descartados de la entrada", "rm_inbox_help": "Archivos tirados desde la entrada. Abra uno para verlo, devuélvalo a la entrada o bórrelo para siempre.", "rm_inbox_back": "Volver a la entrada", "rm_inbox_back_done": "De vuelta en la entrada.", "err_nodoc": "Ese documento no existe."});
Object.assign(T.en, {"rm_help": "Removed files wait in the removed folder and come back to their place when you restore them. Delete for good only when you are sure."});
Object.assign(T.pt, {"rm_help": "Os ficheiros removidos esperam na pasta de removidos e voltam ao seu lugar quando os restaura. Apague para sempre só quando tiver a certeza."});
Object.assign(T.fr, {"rm_help": "Les fichiers supprimés attendent dans le dossier des supprimés et reprennent leur place quand vous les rétablissez. Supprimez définitivement seulement si vous êtes sûr."});
Object.assign(T.es, {"rm_help": "Los archivos eliminados esperan en la carpeta de eliminados y vuelven a su sitio al restaurarlos. Borre para siempre solo si está seguro."});
Object.assign(T.en, {"pf_view_thumbs": "Thumbnails", "pf_view_list": "List"});
Object.assign(T.pt, {"pf_view_thumbs": "Miniaturas", "pf_view_list": "Lista"});
Object.assign(T.fr, {"pf_view_thumbs": "Miniatures", "pf_view_list": "Liste"});
Object.assign(T.es, {"pf_view_thumbs": "Miniaturas", "pf_view_list": "Lista"});
Object.assign(T.en, {"rm_list": "Removed and discarded"});
Object.assign(T.pt, {"rm_list": "Removidos e descartados"});
Object.assign(T.fr, {"rm_list": "Supprimés et écartés"});
Object.assign(T.es, {"rm_list": "Eliminados y descartados"});
Object.assign(T.en, {"dn_inv": "Invoice number", "dn_receipt": "Receipt number", "dn_credit": "Credit note number", "dn_debit": "Debit note number", "dn_slip": "Slip number", "dn_ref": "Reference or number", "tax_pt": "NIF", "tax_ch": "UID / IDE number (CHE)", "tax_eu": "VAT number", "tax_both": "NIF / UID number", "rel_settles": "Invoice this settles", "rel_corrects": "Invoice this corrects", "dm_where": "Will be kept in", "dm_help_project": "A document of a project: proposal, contract, release, call sheet and so on. It lives in the project folder.", "dm_help_party": "A document of a person or company: ID, licence, insurance, contract. It lives in that supplier, client or person's folder.", "ds_invoice": "The bill for a sale or a purchase. Needs who, the date and the invoice number. It is counted in the accounts and VAT.", "ds_invoice_receipt": "A bill that is already paid. Needs who, the date and the number. Counted in the accounts and VAT, marked as paid.", "ds_simplified": "A short invoice for small sales, often without the buyer's tax number. Needs who (the shop is enough), the date and the number. Counted in the accounts and VAT, marked as paid.", "ds_receipt": "Proof that an invoice was paid. Needs who and the date. Link it to the invoice it settles and that invoice becomes paid. It is not an expense by itself.", "ds_credit_note": "Cancels or reduces an invoice that was already issued. Needs who, the date and its own number. Link it to the invoice it corrects. It counts as a negative amount.", "ds_debit_note": "Adds to an invoice that was already issued. Needs who, the date and its own number. Link it to the invoice it corrects.", "ds_sale_slip": "The till slip of a purchase. Needs who (the shop) and the date. Counted as paid.", "ds_state_payment": "A payment to the tax office or social security. Needs the date and the amount. The reference on the slip is the number.", "ds_bank_transfer": "Proof of a transfer. Needs who, the date and the amount. Link it to the invoice it pays and that invoice becomes paid.", "ds_direct_debit": "Proof of an automatic debit. Needs who, the date and the amount. Link it to the invoice it pays and that invoice becomes paid.", "ds_bank_statement": "The statement of an account. Needs only the date (the month). It is kept with the payments and is not an invoice.", "ds_proforma": "A quote or pro forma. Needs who and the date. It is not counted in the accounts until it becomes an invoice.", "ds_contract": "A signed agreement. Needs who and the date. It is kept, not counted in the accounts.", "ds_other": "Anything else that belongs to the accounts. Needs who and the date."});
Object.assign(T.pt, {"dn_inv": "N.º da fatura", "dn_receipt": "N.º do recibo", "dn_credit": "N.º da nota de crédito", "dn_debit": "N.º da nota de débito", "dn_slip": "N.º do talão", "dn_ref": "Referência ou número", "tax_pt": "NIF", "tax_ch": "N.º IDE / UID (CHE)", "tax_eu": "N.º de IVA", "tax_both": "NIF / N.º UID", "rel_settles": "Fatura que paga", "rel_corrects": "Fatura que corrige", "dm_where": "Fica guardado em", "dm_help_project": "Documento de um projeto: proposta, contrato, autorização, folha de rodagem e outros. Fica na pasta do projeto.", "dm_help_party": "Documento de uma pessoa ou empresa: identificação, licença, seguro, contrato. Fica na pasta desse fornecedor, cliente ou pessoa.", "ds_invoice": "A conta de uma venda ou de uma compra. Precisa de quem, da data e do número da fatura. Conta na contabilidade e no IVA.", "ds_invoice_receipt": "Uma fatura que já foi paga. Precisa de quem, da data e do número. Conta na contabilidade e no IVA, marcada como paga.", "ds_simplified": "Uma fatura curta para vendas pequenas, muitas vezes sem o NIF do comprador. Precisa de quem (basta a loja), da data e do número. Conta na contabilidade e no IVA, marcada como paga.", "ds_receipt": "Prova de que uma fatura foi paga. Precisa de quem e da data. Ligue-a à fatura que paga e essa fatura passa a paga. Não é uma despesa por si só.", "ds_credit_note": "Anula ou reduz uma fatura já emitida. Precisa de quem, da data e do seu próprio número. Ligue-a à fatura que corrige. Conta como valor negativo.", "ds_debit_note": "Acrescenta valor a uma fatura já emitida. Precisa de quem, da data e do seu próprio número. Ligue-a à fatura que corrige.", "ds_sale_slip": "O talão de uma compra. Precisa de quem (a loja) e da data. Conta como paga.", "ds_state_payment": "Um pagamento às Finanças ou à Segurança Social. Precisa da data e do valor. A referência do talão é o número.", "ds_bank_transfer": "Prova de uma transferência. Precisa de quem, da data e do valor. Ligue-a à fatura que paga e essa fatura passa a paga.", "ds_direct_debit": "Prova de um débito automático. Precisa de quem, da data e do valor. Ligue-o à fatura que paga e essa fatura passa a paga.", "ds_bank_statement": "O extrato de uma conta. Precisa só da data (o mês). Fica com os pagamentos e não é uma fatura.", "ds_proforma": "Um orçamento ou pró-forma. Precisa de quem e da data. Não conta na contabilidade até virar fatura.", "ds_contract": "Um acordo assinado. Precisa de quem e da data. Fica guardado e não conta na contabilidade.", "ds_other": "Qualquer outro documento da contabilidade. Precisa de quem e da data."});
Object.assign(T.fr, {"dn_inv": "N° de facture", "dn_receipt": "N° de reçu", "dn_credit": "N° de note de crédit", "dn_debit": "N° de note de débit", "dn_slip": "N° de ticket", "dn_ref": "Référence ou numéro", "tax_pt": "NIF", "tax_ch": "N° IDE / UID (CHE)", "tax_eu": "N° de TVA", "tax_both": "NIF / N° IDE", "rel_settles": "Facture que ce document règle", "rel_corrects": "Facture que ce document corrige", "dm_where": "Sera rangé dans", "dm_help_project": "Un document d'un projet : proposition, contrat, autorisation, feuille de service, etc. Il va dans le dossier du projet.", "dm_help_party": "Un document d'une personne ou d'une société : pièce d'identité, licence, assurance, contrat. Il va dans le dossier de ce fournisseur, client ou personne.", "ds_invoice": "La facture d'une vente ou d'un achat. Demande qui, la date et le numéro de facture. Comptée dans la comptabilité et la TVA.", "ds_invoice_receipt": "Une facture déjà payée. Demande qui, la date et le numéro. Comptée dans la comptabilité et la TVA, marquée payée.", "ds_simplified": "Une facture courte pour les petites ventes, souvent sans le numéro fiscal de l'acheteur. Demande qui (le magasin suffit), la date et le numéro. Comptée dans la comptabilité et la TVA, marquée payée.", "ds_receipt": "La preuve qu'une facture a été payée. Demande qui et la date. Liez-le à la facture qu'il règle et elle passe à payée. Ce n'est pas une dépense en soi.", "ds_credit_note": "Annule ou réduit une facture déjà émise. Demande qui, la date et son propre numéro. Liez-la à la facture qu'elle corrige. Elle compte en négatif.", "ds_debit_note": "Ajoute à une facture déjà émise. Demande qui, la date et son propre numéro. Liez-la à la facture qu'elle corrige.", "ds_sale_slip": "Le ticket de caisse d'un achat. Demande qui (le magasin) et la date. Compté comme payé.", "ds_state_payment": "Un paiement à l'administration fiscale ou aux assurances sociales. Demande la date et le montant. La référence du bulletin est le numéro.", "ds_bank_transfer": "La preuve d'un virement. Demande qui, la date et le montant. Liez-la à la facture qu'elle paie et elle passe à payée.", "ds_direct_debit": "La preuve d'un prélèvement automatique. Demande qui, la date et le montant. Liez-la à la facture qu'elle paie et elle passe à payée.", "ds_bank_statement": "Le relevé d'un compte. Demande seulement la date (le mois). Il est rangé avec les paiements et n'est pas une facture.", "ds_proforma": "Un devis ou une pro forma. Demande qui et la date. Elle n'est pas comptée tant qu'elle n'est pas devenue une facture.", "ds_contract": "Un accord signé. Demande qui et la date. Il est conservé, non compté dans la comptabilité.", "ds_other": "Tout autre document de la comptabilité. Demande qui et la date."});
Object.assign(T.es, {"dn_inv": "N.º de factura", "dn_receipt": "N.º de recibo", "dn_credit": "N.º de nota de crédito", "dn_debit": "N.º de nota de débito", "dn_slip": "N.º de tique", "dn_ref": "Referencia o número", "tax_pt": "NIF", "tax_ch": "N.º IDE / UID (CHE)", "tax_eu": "N.º de IVA", "tax_both": "NIF / N.º UID", "rel_settles": "Factura que salda", "rel_corrects": "Factura que corrige", "dm_where": "Se guardará en", "dm_help_project": "Un documento de un proyecto: propuesta, contrato, autorización, hoja de rodaje y otros. Va a la carpeta del proyecto.", "dm_help_party": "Un documento de una persona o empresa: identificación, licencia, seguro, contrato. Va a la carpeta de ese proveedor, cliente o persona.", "ds_invoice": "La factura de una venta o de una compra. Pide quién, la fecha y el número de factura. Cuenta en la contabilidad y el IVA.", "ds_invoice_receipt": "Una factura ya pagada. Pide quién, la fecha y el número. Cuenta en la contabilidad y el IVA, marcada como pagada.", "ds_simplified": "Una factura corta para ventas pequeñas, a menudo sin el número fiscal del comprador. Pide quién (basta la tienda), la fecha y el número. Cuenta en la contabilidad y el IVA, marcada como pagada.", "ds_receipt": "Prueba de que una factura se pagó. Pide quién y la fecha. Vincúlelo a la factura que salda y esa factura pasa a pagada. No es un gasto por sí solo.", "ds_credit_note": "Anula o reduce una factura ya emitida. Pide quién, la fecha y su propio número. Vincúlela a la factura que corrige. Cuenta como importe negativo.", "ds_debit_note": "Suma a una factura ya emitida. Pide quién, la fecha y su propio número. Vincúlela a la factura que corrige.", "ds_sale_slip": "El tique de una compra. Pide quién (la tienda) y la fecha. Cuenta como pagado.", "ds_state_payment": "Un pago a Hacienda o a la Seguridad Social. Pide la fecha y el importe. La referencia del impreso es el número.", "ds_bank_transfer": "Prueba de una transferencia. Pide quién, la fecha y el importe. Vincúlela a la factura que paga y esa factura pasa a pagada.", "ds_direct_debit": "Prueba de una domiciliación. Pide quién, la fecha y el importe. Vincúlela a la factura que paga y esa factura pasa a pagada.", "ds_bank_statement": "El extracto de una cuenta. Pide solo la fecha (el mes). Se guarda con los pagos y no es una factura.", "ds_proforma": "Un presupuesto o proforma. Pide quién y la fecha. No cuenta en la contabilidad hasta que se convierta en factura.", "ds_contract": "Un acuerdo firmado. Pide quién y la fecha. Se guarda, no cuenta en la contabilidad.", "ds_other": "Cualquier otro documento de la contabilidad. Pide quién y la fecha."});
Object.assign(T.en, {"op_declined": "Proposal not accepted (kept in the client's folder)"});
Object.assign(T.pt, {"op_declined": "Proposta não aceite (fica na pasta do cliente)"});
Object.assign(T.fr, {"op_declined": "Proposition non acceptée (gardée dans le dossier du client)"});
Object.assign(T.es, {"op_declined": "Propuesta no aceptada (se guarda en la carpeta del cliente)"});
Object.assign(T.en, {"reorg_help": "If you change the folder language, the month folders or the file names, every filed document is moved to match. Nothing is deleted, and every copy is checked before and after.", "reorg_now": "Arrange the archive now", "reorg_running": "Arranging the archive: {d} of {n} documents", "reorg_done": "The archive is arranged: {n} documents moved, every copy checked.", "reorg_bad": "{n} documents moved. {f} could not be moved and stay where they were. Every copy is still whole.", "reorg_last": "Last arranged on {w}: {n} moved, {f} not moved."});
Object.assign(T.pt, {"reorg_help": "Se mudar a língua das pastas, as pastas dos meses ou os nomes dos ficheiros, todos os documentos arquivados são movidos para corresponder. Nada é apagado e cada cópia é verificada antes e depois.", "reorg_now": "Organizar o arquivo agora", "reorg_running": "A organizar o arquivo: {d} de {n} documentos", "reorg_done": "O arquivo está organizado: {n} documentos movidos, todas as cópias verificadas.", "reorg_bad": "{n} documentos movidos. {f} não puderam ser movidos e ficam onde estavam. Todas as cópias continuam intactas.", "reorg_last": "Última organização em {w}: {n} movidos, {f} não movidos."});
Object.assign(T.fr, {"reorg_help": "Si vous changez la langue des dossiers, les dossiers de mois ou les noms de fichiers, chaque document classé est déplacé en conséquence. Rien n'est supprimé et chaque copie est vérifiée avant et après.", "reorg_now": "Ranger les archives maintenant", "reorg_running": "Rangement des archives : {d} sur {n} documents", "reorg_done": "Les archives sont rangées : {n} documents déplacés, chaque copie vérifiée.", "reorg_bad": "{n} documents déplacés. {f} n'ont pas pu l'être et restent où ils étaient. Toutes les copies sont intactes.", "reorg_last": "Dernier rangement le {w} : {n} déplacés, {f} non déplacés."});
Object.assign(T.es, {"reorg_help": "Si cambia el idioma de las carpetas, las carpetas de los meses o los nombres de los archivos, cada documento archivado se mueve para coincidir. No se borra nada y cada copia se comprueba antes y después.", "reorg_now": "Ordenar el archivo ahora", "reorg_running": "Ordenando el archivo: {d} de {n} documentos", "reorg_done": "El archivo está ordenado: {n} documentos movidos, cada copia comprobada.", "reorg_bad": "{n} documentos movidos. {f} no se pudieron mover y siguen donde estaban. Todas las copias siguen intactas.", "reorg_last": "Último orden el {w}: {n} movidos, {f} sin mover."});
Object.assign(T.en, {"folder_lang_help": "The language of the folder names. Changing it moves every filed document to the new names, nothing is lost."});
Object.assign(T.pt, {"folder_lang_help": "A língua dos nomes das pastas. Mudá-la move todos os documentos arquivados para os novos nomes, sem perder nada."});
Object.assign(T.fr, {"folder_lang_help": "La langue des noms de dossiers. La changer déplace chaque document classé vers les nouveaux noms, rien n'est perdu."});
Object.assign(T.es, {"folder_lang_help": "El idioma de los nombres de carpeta. Cambiarlo mueve cada documento archivado a los nuevos nombres, sin perder nada."});

Object.assign(T.en, {"bd_open": "Open", "bd_accept_back": "Accepted after all: bring back and confirm", "bd_accept_q": "This proposal was accepted after all? It comes back to the active projects, confirmed.", "bd_back_done": "Back in the active projects"});
Object.assign(T.pt, {"bd_open": "Abrir", "bd_accept_back": "Afinal foi aceite: voltar a ativar e confirmar", "bd_accept_q": "Esta proposta foi aceite afinal? Volta aos projetos ativos, confirmada.", "bd_back_done": "De volta aos projetos ativos"});
Object.assign(T.fr, {"bd_open": "Ouvrir", "bd_accept_back": "Finalement accepté : réactiver et confirmer", "bd_accept_q": "Cette proposition a finalement été acceptée ? Elle revient dans les projets actifs, confirmée.", "bd_back_done": "De retour dans les projets actifs"});
Object.assign(T.es, {"bd_open": "Abrir", "bd_accept_back": "Al final se aceptó: reactivar y confirmar", "bd_accept_q": "¿Esta propuesta se aceptó al final? Vuelve a los proyectos activos, confirmada.", "bd_back_done": "De vuelta en los proyectos activos"});
Object.assign(T.en, {"note_hint": "Double-click to edit, right-click for more", "note_to_task": "Make a task from this note", "note_copy": "Copy", "note_del_q": "Remove this note?", "costs_total": "Total costs", "costs_unpaid_n": "{n} not paid yet"});
Object.assign(T.pt, {"note_hint": "Duplo clique para editar, botao direito para mais", "note_to_task": "Criar tarefa a partir desta nota", "note_copy": "Copiar", "note_del_q": "Remover esta nota?", "costs_total": "Total de custos", "costs_unpaid_n": "{n} por pagar"});
Object.assign(T.fr, {"note_hint": "Double-clic pour modifier, clic droit pour plus", "note_to_task": "Creer une tache depuis cette note", "note_copy": "Copier", "note_del_q": "Supprimer cette note ?", "costs_total": "Total des couts", "costs_unpaid_n": "{n} a payer"});
Object.assign(T.es, {"note_hint": "Doble clic para editar, clic derecho para mas", "note_to_task": "Crear tarea desde esta nota", "note_copy": "Copiar", "note_del_q": "Quitar esta nota?", "costs_total": "Total de costes", "costs_unpaid_n": "{n} sin pagar"});
Object.assign(T.en, {"dy_range": "Several days", "dy_range_from": "First day", "dy_range_n": "How many days", "dy_range_help": "Creates one shoot day per date, one after the other. Edit each day afterwards for crew and call time.", "pd_title": "Post-production by shoot day", "pd_ingest": "Footage copied", "pd_selects": "Selects", "pd_rough": "Rough cut", "pd_final": "Final", "pd_help": "Tick each step as it is done. The date is kept."});
Object.assign(T.pt, {"dy_range": "Varios dias", "dy_range_from": "Primeiro dia", "dy_range_n": "Quantos dias", "dy_range_help": "Cria um dia de rodagem por data, seguidos. Depois edite cada dia para equipa e hora de chamada.", "pd_title": "Pos-producao por dia de rodagem", "pd_ingest": "Material copiado", "pd_selects": "Selecao", "pd_rough": "Primeiro corte", "pd_final": "Final", "pd_help": "Marque cada passo quando estiver feito. A data fica guardada."});
Object.assign(T.fr, {"dy_range": "Plusieurs jours", "dy_range_from": "Premier jour", "dy_range_n": "Combien de jours", "dy_range_help": "Cree un jour de tournage par date, a la suite. Modifiez ensuite chaque jour pour l'equipe et l'heure d'appel.", "pd_title": "Post-production par jour de tournage", "pd_ingest": "Rushes copies", "pd_selects": "Selection", "pd_rough": "Premier montage", "pd_final": "Final", "pd_help": "Cochez chaque etape une fois faite. La date est conservee."});
Object.assign(T.es, {"dy_range": "Varios dias", "dy_range_from": "Primer dia", "dy_range_n": "Cuantos dias", "dy_range_help": "Crea un dia de rodaje por fecha, seguidos. Despues edite cada dia para equipo y hora de llamada.", "pd_title": "Postproduccion por dia de rodaje", "pd_ingest": "Material copiado", "pd_selects": "Seleccion", "pd_rough": "Primer montaje", "pd_final": "Final", "pd_help": "Marque cada paso al terminarlo. La fecha se guarda."});
Object.assign(T.en, {"dup_same_file": "This exact file is already in the archive.", "dup_same_number": "An invoice with this number is already in the archive (different file).", "dup_where": "Filed in", "dup_open": "Open the filed invoice", "dup_help": "Same number but not the same invoice (an old invoice from before the program, another client or amount)? Open the filed one to change its number, client, amount or project, or press File anyway."});
Object.assign(T.pt, {"dup_same_file": "Este mesmo ficheiro ja esta no arquivo.", "dup_same_number": "Ja existe no arquivo uma fatura com este numero (outro ficheiro).", "dup_where": "Arquivada em", "dup_open": "Abrir a fatura arquivada", "dup_help": "Mesmo numero mas nao e a mesma fatura (uma fatura antiga de antes do programa, outro cliente ou valor)? Abra a arquivada para mudar o numero, cliente, valor ou projeto, ou carregue em Arquivar mesmo assim."});
Object.assign(T.fr, {"dup_same_file": "Ce fichier exact est deja dans l'archive.", "dup_same_number": "Une facture avec ce numero est deja dans l'archive (autre fichier).", "dup_where": "Classee dans", "dup_open": "Ouvrir la facture classee", "dup_help": "Meme numero mais pas la meme facture (ancienne facture d'avant le programme, autre client ou montant) ? Ouvrez celle qui est classee pour changer son numero, client, montant ou projet, ou appuyez sur Classer quand meme."});
Object.assign(T.es, {"dup_same_file": "Este mismo archivo ya esta en el archivo.", "dup_same_number": "Ya hay una factura con este numero (otro archivo).", "dup_where": "Archivada en", "dup_open": "Abrir la factura archivada", "dup_help": "Mismo numero pero no es la misma factura? Abra la archivada para cambiar su numero, cliente, importe o proyecto, o pulse Archivar de todos modos."});
Object.assign(T.en, {"party_client": "Client", "party_supplier": "Supplier", "party_from_project": "taken from the project if left empty"});
Object.assign(T.pt, {"party_client": "Cliente", "party_supplier": "Fornecedor", "party_from_project": "vem do projeto se ficar vazio"});
Object.assign(T.fr, {"party_client": "Client", "party_supplier": "Fournisseur", "party_from_project": "repris du projet si laisse vide"});
Object.assign(T.es, {"party_client": "Cliente", "party_supplier": "Proveedor", "party_from_project": "viene del proyecto si queda vacio"});

Object.assign(T.en, {"biz_flip": "Client project", "biz_own": "Own production", "pj_kind": "Kind of project", "own_budget": "Budget (your own money)", "own_card": "Own production", "own_invested": "Put in", "own_earned": "Earned back", "own_open": "Still open", "own_left": "Left of the budget", "own_help": "No client, proposal or invoicing here. Everything you spend counts as money put in. Revenue (a sale, licensing, a platform payout) is added on the last step.", "own_rev_title": "Revenue", "own_rev_help": "Money this production brought back, with where it came from. It counts in your income.", "own_rev_source": "Source", "own_rev_none": "Nothing earned back yet.", "own_rev_new": "Add revenue", "own_rev_src_ph": "YouTube, a licence, a sale", "own_rev_add": "Add revenue", "own_rev_del_q": "Remove this revenue line?", "ent_books": "Books", "ent_company": "Company", "ent_independent": "Independent", "ent_always": "always", "ent_now": "now", "ent_edit": "Edit", "ent_new": "New entity from a date", "ent_help": "Income and costs that were paid, inside the dates of this entity, without VAT. A document belongs to the entity of its date.", "ent_open_amounts": "Still to be paid: income {i}, costs {c}.", "ent_funds_start": "Starting funds", "ent_funds_left": "Funds left", "ent_months_left": "Months left at the recent spend", "ent_avg_spend": "Average spend per month (last 6 months)", "ent_funds_help": "Starting funds, plus income received, minus costs paid, plus money you put in, minus money you take out. Amounts as paid, with VAT.", "ent_no_funds": "No starting funds set. Nothing changes without them.", "ent_set_funds": "Set starting funds", "ent_moves": "Money you put in or take out", "ent_moves_none": "None yet.", "ent_move_kind": "Kind", "ent_move_add": "Add", "mv_capital": "Capital put in", "mv_loan": "Loan from the owner", "mv_withdrawal": "Withdrawal", "mv_salary": "Salary", "mv_dividend": "Dividend", "mv_loan_repay": "Loan paid back", "own_reports": "Own productions", "own_reports_help": "Put in is what these productions cost. Earned back is the revenue and the invoices issued on them. Still open is the difference.", "ent_name": "Name", "ent_kind": "Kind", "ent_tax": "Tax number", "ent_country": "Country (2 letters)", "ent_start": "Starts on", "ent_end": "Ends on", "ent_funds": "Starting funds", "ent_funds_ph": "empty = none", "ent_funds_note": "Starting funds are optional: your savings for an independent, the opening capital for a company. Leave it empty and the program works as before.", "ent_new_help": "Use this when you open a company or change how you work. The entity that is open ends the day before. Nothing is deleted or moved: every document belongs to the entity of its date.", "ent_title": "Entities", "ent_settings_help": "The sets of books you work in: independent, company. Each has its own dates and optional starting funds. The reports follow them.", "err_entity_before": "The new entity must start after the one before it.", "err_move_kind": "Choose what kind of movement it is."});
Object.assign(T.pt, {"biz_flip": "Projeto de cliente", "biz_own": "Produção própria", "pj_kind": "Tipo de projeto", "own_budget": "Orçamento (dinheiro seu)", "own_card": "Produção própria", "own_invested": "Investido", "own_earned": "Recuperado", "own_open": "Ainda em aberto", "own_left": "Resta do orçamento", "own_help": "Sem cliente, proposta nem faturação. Tudo o que gasta conta como dinheiro investido. As receitas (uma venda, uma licença, um pagamento de plataforma) juntam-se no último passo.", "own_rev_title": "Receitas", "own_rev_help": "O dinheiro que esta produção trouxe de volta, e de onde veio. Conta nos seus rendimentos.", "own_rev_source": "Origem", "own_rev_none": "Ainda nada recuperado.", "own_rev_new": "Juntar receita", "own_rev_src_ph": "YouTube, uma licença, uma venda", "own_rev_add": "Juntar receita", "own_rev_del_q": "Remover esta receita?", "ent_books": "Contas", "ent_company": "Empresa", "ent_independent": "Independente", "ent_always": "sempre", "ent_now": "agora", "ent_edit": "Editar", "ent_new": "Nova entidade a partir de uma data", "ent_help": "Rendimentos e custos pagos, dentro das datas desta entidade, sem IVA. Um documento pertence à entidade da sua data.", "ent_open_amounts": "Ainda por pagar: rendimentos {i}, custos {c}.", "ent_funds_start": "Fundos iniciais", "ent_funds_left": "Fundos que restam", "ent_months_left": "Meses que restam ao gasto recente", "ent_avg_spend": "Gasto médio por mês (últimos 6 meses)", "ent_funds_help": "Fundos iniciais, mais rendimentos recebidos, menos custos pagos, mais dinheiro que pôs, menos dinheiro que tirou. Valores como pagos, com IVA.", "ent_no_funds": "Sem fundos iniciais. Nada muda sem eles.", "ent_set_funds": "Definir fundos iniciais", "ent_moves": "Dinheiro que pôs ou tirou", "ent_moves_none": "Nenhum ainda.", "ent_move_kind": "Tipo", "ent_move_add": "Juntar", "mv_capital": "Capital realizado", "mv_loan": "Suprimento do sócio", "mv_withdrawal": "Levantamento", "mv_salary": "Salário", "mv_dividend": "Dividendos", "mv_loan_repay": "Suprimento devolvido", "own_reports": "Produções próprias", "own_reports_help": "Investido é o que estas produções custaram. Recuperado são as receitas e as faturas emitidas nelas. Em aberto é a diferença.", "ent_name": "Nome", "ent_kind": "Tipo", "ent_tax": "NIF", "ent_country": "País (2 letras)", "ent_start": "Começa em", "ent_end": "Termina em", "ent_funds": "Fundos iniciais", "ent_funds_ph": "vazio = nenhum", "ent_funds_note": "Os fundos iniciais são opcionais: as suas poupanças, se é independente, ou o capital inicial, se é empresa. Deixe vazio e o programa funciona como antes.", "ent_new_help": "Use quando abrir uma empresa ou mudar a forma de trabalhar. A entidade aberta termina na véspera. Nada é apagado nem movido: cada documento pertence à entidade da sua data.", "ent_title": "Entidades", "ent_settings_help": "Os conjuntos de contas em que trabalha: independente, empresa. Cada um tem as suas datas e fundos iniciais opcionais. Os relatórios seguem-nos.", "err_entity_before": "A nova entidade tem de começar depois da anterior.", "err_move_kind": "Escolha o tipo de movimento."});
Object.assign(T.fr, {"biz_flip": "Projet client", "biz_own": "Production propre", "pj_kind": "Type de projet", "own_budget": "Budget (votre argent)", "own_card": "Production propre", "own_invested": "Investi", "own_earned": "Récupéré", "own_open": "Encore ouvert", "own_left": "Reste du budget", "own_help": "Pas de client, de proposition ni de facturation. Tout ce que vous dépensez compte comme argent investi. Les revenus (une vente, une licence, un versement de plateforme) s'ajoutent à la dernière étape.", "own_rev_title": "Revenus", "own_rev_help": "L'argent que cette production a rapporté, et d'où il vient. Il compte dans vos revenus.", "own_rev_source": "Source", "own_rev_none": "Rien de récupéré pour l'instant.", "own_rev_new": "Ajouter un revenu", "own_rev_src_ph": "YouTube, une licence, une vente", "own_rev_add": "Ajouter le revenu", "own_rev_del_q": "Supprimer ce revenu ?", "ent_books": "Comptes", "ent_company": "Société", "ent_independent": "Indépendant", "ent_always": "toujours", "ent_now": "maintenant", "ent_edit": "Modifier", "ent_new": "Nouvelle entité à partir d'une date", "ent_help": "Revenus et coûts payés, dans les dates de cette entité, hors TVA. Un document appartient à l'entité de sa date.", "ent_open_amounts": "Encore à payer : revenus {i}, coûts {c}.", "ent_funds_start": "Fonds de départ", "ent_funds_left": "Fonds restants", "ent_months_left": "Mois restants au rythme récent", "ent_avg_spend": "Dépense moyenne par mois (6 derniers mois)", "ent_funds_help": "Fonds de départ, plus revenus encaissés, moins coûts payés, plus l'argent que vous apportez, moins celui que vous retirez. Montants payés, TVA comprise.", "ent_no_funds": "Pas de fonds de départ. Rien ne change sans eux.", "ent_set_funds": "Définir les fonds de départ", "ent_moves": "Argent apporté ou retiré", "ent_moves_none": "Aucun pour l'instant.", "ent_move_kind": "Type", "ent_move_add": "Ajouter", "mv_capital": "Capital apporté", "mv_loan": "Prêt de l'associé", "mv_withdrawal": "Retrait", "mv_salary": "Salaire", "mv_dividend": "Dividende", "mv_loan_repay": "Prêt remboursé", "own_reports": "Productions propres", "own_reports_help": "Investi est ce que ces productions ont coûté. Récupéré, ce sont les revenus et les factures émises dessus. Ouvert est la différence.", "ent_name": "Nom", "ent_kind": "Type", "ent_tax": "Numéro fiscal", "ent_country": "Pays (2 lettres)", "ent_start": "Commence le", "ent_end": "Se termine le", "ent_funds": "Fonds de départ", "ent_funds_ph": "vide = aucun", "ent_funds_note": "Les fonds de départ sont facultatifs : vos économies si vous êtes indépendant, le capital de départ si vous êtes une société. Laissez vide et le programme fonctionne comme avant.", "ent_new_help": "À utiliser quand vous ouvrez une société ou changez de façon de travailler. L'entité ouverte se termine la veille. Rien n'est supprimé ni déplacé : chaque document appartient à l'entité de sa date.", "ent_title": "Entités", "ent_settings_help": "Les jeux de comptes dans lesquels vous travaillez : indépendant, société. Chacun a ses dates et des fonds de départ facultatifs. Les rapports les suivent.", "err_entity_before": "La nouvelle entité doit commencer après la précédente.", "err_move_kind": "Choisissez le type de mouvement."});
Object.assign(T.es, {"biz_flip": "Proyecto de cliente", "biz_own": "Producción propia", "pj_kind": "Tipo de proyecto", "own_budget": "Presupuesto (dinero suyo)", "own_card": "Producción propia", "own_invested": "Invertido", "own_earned": "Recuperado", "own_open": "Aún abierto", "own_left": "Resta del presupuesto", "own_help": "Sin cliente, propuesta ni facturación. Todo lo que gasta cuenta como dinero invertido. Los ingresos (una venta, una licencia, un pago de plataforma) se añaden en el último paso.", "own_rev_title": "Ingresos", "own_rev_help": "El dinero que esta producción devolvió, y de dónde vino. Cuenta en sus ingresos.", "own_rev_source": "Origen", "own_rev_none": "Aún nada recuperado.", "own_rev_new": "Añadir ingreso", "own_rev_src_ph": "YouTube, una licencia, una venta", "own_rev_add": "Añadir ingreso", "own_rev_del_q": "¿Quitar este ingreso?", "ent_books": "Cuentas", "ent_company": "Empresa", "ent_independent": "Autónomo", "ent_always": "siempre", "ent_now": "ahora", "ent_edit": "Editar", "ent_new": "Nueva entidad desde una fecha", "ent_help": "Ingresos y costes pagados, dentro de las fechas de esta entidad, sin IVA. Un documento pertenece a la entidad de su fecha.", "ent_open_amounts": "Aún por pagar: ingresos {i}, costes {c}.", "ent_funds_start": "Fondos iniciales", "ent_funds_left": "Fondos restantes", "ent_months_left": "Meses restantes al gasto reciente", "ent_avg_spend": "Gasto medio por mes (últimos 6 meses)", "ent_funds_help": "Fondos iniciales, más ingresos cobrados, menos costes pagados, más el dinero que aporta, menos el que retira. Importes pagados, con IVA.", "ent_no_funds": "Sin fondos iniciales. Nada cambia sin ellos.", "ent_set_funds": "Definir fondos iniciales", "ent_moves": "Dinero que aporta o retira", "ent_moves_none": "Ninguno aún.", "ent_move_kind": "Tipo", "ent_move_add": "Añadir", "mv_capital": "Capital aportado", "mv_loan": "Préstamo del socio", "mv_withdrawal": "Retirada", "mv_salary": "Salario", "mv_dividend": "Dividendo", "mv_loan_repay": "Préstamo devuelto", "own_reports": "Producciones propias", "own_reports_help": "Invertido es lo que costaron estas producciones. Recuperado son los ingresos y las facturas emitidas en ellas. Abierto es la diferencia.", "ent_name": "Nombre", "ent_kind": "Tipo", "ent_tax": "Número fiscal", "ent_country": "País (2 letras)", "ent_start": "Empieza el", "ent_end": "Termina el", "ent_funds": "Fondos iniciales", "ent_funds_ph": "vacío = ninguno", "ent_funds_note": "Los fondos iniciales son opcionales: sus ahorros si es autónomo, el capital inicial si es empresa. Déjelo vacío y el programa funciona como antes.", "ent_new_help": "Úselo cuando abra una empresa o cambie su forma de trabajar. La entidad abierta termina el día anterior. No se borra ni se mueve nada: cada documento pertenece a la entidad de su fecha.", "ent_title": "Entidades", "ent_settings_help": "Los juegos de cuentas en que trabaja: autónomo, empresa. Cada uno tiene sus fechas y fondos iniciales opcionales. Los informes los siguen.", "err_entity_before": "La nueva entidad debe empezar después de la anterior.", "err_move_kind": "Elija el tipo de movimiento."});

Object.assign(T.en, {"stab_ent": "Entities", "sx_from_list": "Role from the price list", "sx_from_list_help": "Fills in the role and the regular rate ({tiers}). Change either one after."});
Object.assign(T.pt, {"stab_ent": "Entidades", "sx_from_list": "Função da lista de preços", "sx_from_list_help": "Preenche a função e a taxa normal ({tiers}). Pode alterar depois."});
Object.assign(T.fr, {"stab_ent": "Entités", "sx_from_list": "Rôle de la liste de prix", "sx_from_list_help": "Remplit le rôle et le tarif normal ({tiers}). Modifiable ensuite."});
Object.assign(T.es, {"stab_ent": "Entidades", "sx_from_list": "Función de la lista de precios", "sx_from_list_help": "Rellena la función y la tarifa normal ({tiers}). Se puede cambiar después."});
