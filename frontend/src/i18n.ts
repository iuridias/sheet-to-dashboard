import { createContext, useContext } from "react";
import type { Field, ProblemType } from "./api";

export type Language = "en" | "pt";

const en = {
  locale: "en-US",
  sample: "sample-sales.xlsx",
  report: "sales-report",
  title: "Turn a sales spreadsheet into a dashboard",
  uploadNote: "CSV or Excel, up to 4 MB. Files are read in memory and never stored.",
  drop: "Drop your file here",
  reading: "Reading your file…",
  choose: "Choose file",
  trySample: "Try with sample data",
  fileInput: "Spreadsheet file",
  needsTitle: "What the file needs",
  needs: "One row per order, with a date, an order ID, a category and an amount. The columns can have any name and order.",
  newFile: "New file",
  matchTitle: "Match your columns",
  matchNote: "Tell us which column has each piece of information.",
  chooseColumn: "Choose a column",
  checkRows: "Check rows",
  checking: "Checking…",
  missingColumn: "Choose a column for every field.",
  fields: { date: "Date", order_id: "Order ID", category: "Category", amount: "Amount" } as Record<Field, string>,
  reviewTitle: "Review the problems",
  allGood: "Everything looks good",
  rowsRead: (total: string, valid: string, invalid: string) => `${total} rows read, ${valid} valid, ${invalid} with problems`,
  continue: "Continue with valid rows",
  seeDashboard: "See dashboard",
  datesMean: "Dates like 03/04 mean",
  dayFirst: "3 April (day first)",
  monthFirst: "March 4 (month first)",
  changeColumns: "Change columns",
  noValidRows: "No row can be used yet. Check the options above, or fix the file and send it again.",
  problemsByType: "Problems by type",
  problemsFound: "Problems found",
  headers: ["Row", "Column", "Value", "Problem"],
  empty: "(empty)",
  problems: {
    invalid_date: "Invalid date",
    invalid_amount: "Invalid amount",
    missing_value: "Missing value",
    duplicate: "Repeated order",
  } as Record<ProblemType, string>,
  showingFirst: (shown: string, total: string) => `Showing the first ${shown} of ${total}. The Excel report has all of them.`,
  overview: "Sales overview",
  period: (from: string, to: string) => `${from} to ${to}`,
  leftOut: (rows: string) => `${rows} rows left out`,
  currency: "Currency",
  excel: "Download Excel",
  pdf: "Download PDF",
  preparing: "Preparing…",
  revenue: "Revenue",
  orders: "Orders",
  averageOrder: "Average order",
  byMonth: "Revenue by month",
  lastMonths: (count: string) => `Last ${count} months`,
  byCategory: "Revenue by category",
  others: (count: string) => `${count} more`,
  errors: {
    unknown: "Something went wrong. Try again.",
    offline: "Could not reach the server. Check your connection and try again.",
    sample: "Could not load the sample. Try again.",
    empty_file: "The file is empty.",
    file_too_large: "The file is larger than 4 MB.",
    old_excel: "Old .xls files are not supported. Save it as .xlsx or .csv.",
    wrong_type: "Use a .csv or .xlsx file.",
    no_data: "The file has no data.",
    no_rows: "The file has a header but no rows.",
    too_many_columns: "The file has more than 60 columns.",
    too_many_rows: "The file has more than 50,000 rows.",
    unreadable_csv: "This CSV could not be read.",
    excel_too_large: "This Excel file is too large when opened.",
    unreadable_excel: "This Excel file could not be read. It may be damaged or protected.",
    bad_mapping: "Choose a different column for each field.",
    no_valid_rows: "There are no valid rows to report.",
  },
};

export type Texts = typeof en;
export type ErrorCode = keyof Texts["errors"];

const pt: Texts = {
  locale: "pt-BR",
  sample: "vendas-exemplo.xlsx",
  report: "relatorio-de-vendas",
  title: "Transforme uma planilha de vendas em um painel",
  uploadNote: "CSV ou Excel, até 4 MB. Os arquivos são lidos na memória e nunca ficam guardados.",
  drop: "Solte seu arquivo aqui",
  reading: "Lendo seu arquivo…",
  choose: "Escolher arquivo",
  trySample: "Testar com dados de exemplo",
  fileInput: "Arquivo da planilha",
  needsTitle: "O que o arquivo precisa ter",
  needs: "Uma linha por pedido, com data, número do pedido, categoria e valor. As colunas podem ter qualquer nome e ordem.",
  newFile: "Novo arquivo",
  matchTitle: "Identifique suas colunas",
  matchNote: "Diga qual coluna tem cada informação.",
  chooseColumn: "Escolha uma coluna",
  checkRows: "Conferir linhas",
  checking: "Conferindo…",
  missingColumn: "Escolha uma coluna para cada campo.",
  fields: { date: "Data", order_id: "Número do pedido", category: "Categoria", amount: "Valor" },
  reviewTitle: "Revise os problemas",
  allGood: "Está tudo certo",
  rowsRead: (total, valid, invalid) => `${total} linhas lidas, ${valid} válidas, ${invalid} com problemas`,
  continue: "Continuar com as linhas válidas",
  seeDashboard: "Ver painel",
  datesMean: "Datas como 03/04 são",
  dayFirst: "3 de abril (dia primeiro)",
  monthFirst: "4 de março (mês primeiro)",
  changeColumns: "Trocar colunas",
  noValidRows: "Nenhuma linha pode ser usada ainda. Confira as opções acima ou corrija o arquivo e envie de novo.",
  problemsByType: "Problemas por tipo",
  problemsFound: "Problemas encontrados",
  headers: ["Linha", "Coluna", "Valor", "Problema"],
  empty: "(vazio)",
  problems: {
    invalid_date: "Data inválida",
    invalid_amount: "Valor inválido",
    missing_value: "Campo vazio",
    duplicate: "Pedido repetido",
  },
  showingFirst: (shown, total) => `Mostrando os primeiros ${shown} de ${total}. O relatório em Excel tem todos.`,
  overview: "Resumo das vendas",
  period: (from, to) => `${from} a ${to}`,
  leftOut: (rows) => `${rows} linhas ficaram de fora`,
  currency: "Moeda",
  excel: "Baixar Excel",
  pdf: "Baixar PDF",
  preparing: "Preparando…",
  revenue: "Faturamento",
  orders: "Pedidos",
  averageOrder: "Valor médio",
  byMonth: "Faturamento por mês",
  lastMonths: (count) => `Últimos ${count} meses`,
  byCategory: "Faturamento por categoria",
  others: (count) => `Outras ${count}`,
  errors: {
    unknown: "Algo deu errado. Tente de novo.",
    offline: "Não foi possível acessar o servidor. Confira sua conexão e tente de novo.",
    sample: "Não foi possível carregar o exemplo. Tente de novo.",
    empty_file: "O arquivo está vazio.",
    file_too_large: "O arquivo tem mais de 4 MB.",
    old_excel: "Arquivos .xls antigos não são aceitos. Salve como .xlsx ou .csv.",
    wrong_type: "Use um arquivo .csv ou .xlsx.",
    no_data: "O arquivo não tem dados.",
    no_rows: "O arquivo tem cabeçalho, mas nenhuma linha.",
    too_many_columns: "O arquivo tem mais de 60 colunas.",
    too_many_rows: "O arquivo tem mais de 50.000 linhas.",
    unreadable_csv: "Não foi possível ler este CSV.",
    excel_too_large: "Este Excel fica grande demais ao ser aberto.",
    unreadable_excel: "Não foi possível ler este Excel. Ele pode estar danificado ou protegido.",
    bad_mapping: "Escolha uma coluna diferente para cada campo.",
    no_valid_rows: "Não há linhas válidas para o relatório.",
  },
};

export const TEXTS: Record<Language, Texts> = { en, pt };

const STORAGE_KEY = "language";

/** The person's last choice, or the first supported language of the browser. */
export function detectLanguage(): Language {
  let saved: string | null = null;
  try {
    saved = localStorage.getItem(STORAGE_KEY);
  } catch {
    // Storage can be blocked. The browser language still works.
  }
  const wanted = [saved, ...navigator.languages].map((tag) => tag?.slice(0, 2).toLowerCase());
  return wanted.find((tag): tag is Language => tag === "en" || tag === "pt") ?? "en";
}

export function saveLanguage(language: Language) {
  try {
    localStorage.setItem(STORAGE_KEY, language);
  } catch {
    // Without storage, the choice lasts until the page is closed.
  }
}

export const TextsContext = createContext<Texts>(en);
export const useTexts = () => useContext(TextsContext);
