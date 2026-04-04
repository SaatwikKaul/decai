import {
  AgentName,
  ChatMessage,
  SessionSummary,
  WorkspaceViewModel,
} from "@/lib/contracts";
import { createMockWorkspaceCollection } from "@/lib/mock-data";

declare global {
  var __deckiMockWorkspaceStore: Map<string, WorkspaceViewModel> | undefined;
}

function getInitialStore() {
  return new Map(Object.entries(createMockWorkspaceCollection()));
}

function getStore() {
  if (!globalThis.__deckiMockWorkspaceStore) {
    globalThis.__deckiMockWorkspaceStore = getInitialStore();
  }

  return globalThis.__deckiMockWorkspaceStore;
}

function cloneWorkspace(workspace: WorkspaceViewModel) {
  return structuredClone(workspace);
}

function syncSessionsAcrossStore(sessions: SessionSummary[]) {
  for (const [sessionId, workspace] of getStore().entries()) {
    getStore().set(sessionId, {
      ...workspace,
      sessions: structuredClone(sessions),
    });
  }
}

function updateSessionSummaries(
  sessions: SessionSummary[],
  activeSessionId: string,
  lastUpdated: string
) {
  return sessions.map((session) =>
    session.id === activeSessionId ? { ...session, lastUpdated, unread: false } : session
  );
}

function nowLabel() {
  return new Date().toLocaleTimeString([], {
    hour: "2-digit",
    minute: "2-digit",
  });
}

function formatTurnId(prefix: string) {
  return `${prefix}-${Date.now().toString(36)}`;
}

function buildFollowUpTable(workspace: WorkspaceViewModel, content: string) {
  const mentionsTechnology = /technology/i.test(content);
  const title = mentionsTechnology
    ? "Technology margin concentration"
    : "Follow-up diagnostic slice";
  const goal = mentionsTechnology
    ? "Validate whether Technology concentration explains margin pressure."
    : "Ground the follow-up question in a narrower comparison slice.";

  return {
    resultId: formatTurnId("qr-followup"),
    title,
    goal,
    sql: mentionsTechnology
      ? `SELECT category, region, SUM(sales) AS sales, SUM(profit) AS profit, AVG(discount) AS avg_discount FROM ${workspace.dataset.workingTableName} WHERE category = 'Technology' GROUP BY 1,2 ORDER BY profit ASC;`
      : `SELECT region, category, SUM(sales) AS sales, SUM(profit) AS profit FROM ${workspace.dataset.workingTableName} GROUP BY 1,2 ORDER BY profit ASC;`,
    columns: mentionsTechnology
      ? ["category", "region", "sales", "profit", "avg_discount"]
      : ["region", "category", "sales", "profit"],
    previewRows: mentionsTechnology
      ? [
          {
            category: "Technology",
            region: "West",
            sales: 61240,
            profit: -2840,
            avg_discount: 0.29,
          },
          {
            category: "Technology",
            region: "Central",
            sales: 38120,
            profit: 820,
            avg_discount: 0.19,
          },
          {
            category: "Technology",
            region: "South",
            sales: 29810,
            profit: 1730,
            avg_discount: 0.14,
          },
        ]
      : [
          { region: "West", category: "Technology", sales: 61240, profit: -2840 },
          { region: "Central", category: "Furniture", sales: 44780, profit: 1230 },
          { region: "South", category: "Office Supplies", sales: 29450, profit: 1940 },
        ],
    previewRowCount: 3,
    totalRowCount: 12,
    truncated: true,
  };
}

function buildFollowUpArtifact(tableId: string, content: string) {
  const mentionsTechnology = /technology/i.test(content);

  return {
    id: formatTurnId("artifact"),
    title: mentionsTechnology
      ? "Technology concentration confirmed"
      : "Follow-up finding recorded",
    kind: "finding" as const,
    description: mentionsTechnology
      ? "The additional slice keeps the pressure concentrated in West Technology instead of showing a broad category-wide spread."
      : "The follow-up comparison reinforces the current analytical direction without requiring a specialist handoff.",
    sourceResultId: tableId,
    stat: mentionsTechnology ? "72% of decline" : "grounded",
  };
}

function buildAssistantReply(workspace: WorkspaceViewModel, content: string): ChatMessage {
  const mentionsTechnology = /technology/i.test(content);

  return {
    id: formatTurnId("msg"),
    role: "assistant",
    agent: workspace.activeAgent,
    createdAt: nowLabel(),
    content: mentionsTechnology
      ? "The follow-up keeps the story narrow rather than broad. Margin pressure is still concentrated in Technology, and specifically in the West, instead of spreading evenly across categories."
      : "I ran a narrower comparison so the follow-up stays grounded in the working table. The pattern still supports the current thesis, with no evidence yet that ownership should hand off.",
    insights: mentionsTechnology
      ? [
          "Technology still explains most of the margin deterioration.",
          "West remains the dominant region within that category slice.",
        ]
      : [
          "The follow-up narrows uncertainty without changing the active specialist.",
        ],
  };
}

export async function listMockSessions() {
  const firstWorkspace = getStore().values().next().value as WorkspaceViewModel | undefined;

  return firstWorkspace?.sessions ?? [];
}

export async function getMockWorkspace(sessionId: string) {
  const workspace = getStore().get(sessionId);

  if (!workspace) {
    return null;
  }

  return cloneWorkspace(workspace);
}

export async function submitMockMessage(sessionId: string, content: string) {
  const workspace = getStore().get(sessionId);

  if (!workspace) {
    return null;
  }

  const nextWorkspace = cloneWorkspace(workspace);
  const userMessage: ChatMessage = {
    id: formatTurnId("msg"),
    role: "user",
    createdAt: nowLabel(),
    content,
  };
  const table = buildFollowUpTable(nextWorkspace, content);
  const artifact = buildFollowUpArtifact(table.resultId, content);
  const assistantMessage = buildAssistantReply(nextWorkspace, content);

  assistantMessage.tables = [table];
  assistantMessage.artifacts = [...(assistantMessage.artifacts ?? []), artifact];

  nextWorkspace.session.lastUpdated = "Just now";
  nextWorkspace.sessions = updateSessionSummaries(
    nextWorkspace.sessions,
    sessionId,
    nextWorkspace.session.lastUpdated
  );
  nextWorkspace.conversation = [...nextWorkspace.conversation, userMessage, assistantMessage];
  nextWorkspace.queryResults = [...nextWorkspace.queryResults, table];
  nextWorkspace.evidenceArtifacts = [...nextWorkspace.evidenceArtifacts, artifact];
  nextWorkspace.sqlTrace = [
    ...nextWorkspace.sqlTrace,
    {
      resultId: table.resultId,
      goal: table.goal,
      sql: table.sql,
      status: "succeeded",
      targetTable: nextWorkspace.dataset.workingTableName,
      rowCount: table.totalRowCount,
      columns: table.columns,
    },
  ];

  if (nextWorkspace.activeAgent === "data_prep") {
    nextWorkspace.activeAgent = "analysis" satisfies AgentName;
  }

  getStore().set(sessionId, nextWorkspace);
  syncSessionsAcrossStore(nextWorkspace.sessions);

  return cloneWorkspace(nextWorkspace);
}
