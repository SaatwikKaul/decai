import { WorkspaceViewModel } from "@/lib/contracts";

export const workspaceMock: WorkspaceViewModel = {
  session: {
    id: "session-hero-q4",
    title: "Profit decline investigation",
    datasetName: "hero_retail.csv",
    lastUpdated: "2 min ago",
  },
  sessions: [
    {
      id: "session-hero-q4",
      title: "Profit decline investigation",
      datasetName: "hero_retail.csv",
      lastUpdated: "2 min ago",
    },
    {
      id: "session-region-dive",
      title: "Regional variance check",
      datasetName: "hero_retail.csv",
      lastUpdated: "Yesterday",
      unread: true,
    },
    {
      id: "session-ops-cleanup",
      title: "Data prep for returns analysis",
      datasetName: "ops_returns.csv",
      lastUpdated: "Mar 28",
    },
  ],
  dataset: {
    fileName: "hero_retail.csv",
    rowCount: 12482,
    columnCount: 16,
    sourceTableName: "source_hero_retail",
    workingTableName: "working_hero_retail_v3",
    workingTableVersion: 3,
    metricColumns: ["sales", "profit", "discount", "quantity"],
    dimensionColumns: ["region", "category", "segment", "ship_mode"],
    timeColumns: ["order_date", "ship_date"],
  },
  datasetVersions: [
    {
      version: 1,
      label: "Raw import",
      tableName: "working_hero_retail_v1",
      changeSummary: "Workspace initialized from immutable source file.",
    },
    {
      version: 2,
      label: "Date normalization",
      tableName: "working_hero_retail_v2",
      changeSummary: "Parsed order_date and ship_date into DuckDB date fields.",
    },
    {
      version: 3,
      label: "Quarter index",
      tableName: "working_hero_retail_v3",
      changeSummary: "Added fiscal_quarter derived column for quarter-over-quarter comparison.",
      current: true,
    },
  ],
  activeAgent: "analysis",
  pendingConfirmation:
    "No guarded transformation is pending. Destructive changes will pause here for approval.",
  insightSummaries: [
    "Profit declined 18.4% quarter over quarter while revenue was down only 4.9%.",
    "High-discount Technology orders in the West drove the largest margin compression.",
    "Furniture also weakened, but the scale of impact is materially smaller than Technology.",
  ],
  candidateConclusion:
    "The current evidence points to discount-led margin compression in West-region Technology as the primary driver of the last-quarter profit decline.",
  queryResults: [
    {
      resultId: "qr_profit_by_quarter",
      title: "Quarterly profit trend",
      goal: "Compare revenue and profit across recent quarters.",
      sql: "SELECT fiscal_quarter, SUM(sales) AS sales, SUM(profit) AS profit FROM working_hero_retail_v3 GROUP BY 1 ORDER BY 1 DESC;",
      columns: ["fiscal_quarter", "sales", "profit"],
      previewRows: [
        { fiscal_quarter: "2024-Q4", sales: 185420, profit: 16420 },
        { fiscal_quarter: "2024-Q3", sales: 194990, profit: 20130 },
        { fiscal_quarter: "2024-Q2", sales: 187230, profit: 19840 },
      ],
      previewRowCount: 3,
      totalRowCount: 8,
      truncated: true,
    },
    {
      resultId: "qr_driver_segments",
      title: "Driver segments",
      goal: "Rank region-category combinations contributing to profit decline.",
      sql: "SELECT region, category, SUM(profit) AS profit, AVG(discount) AS avg_discount FROM working_hero_retail_v3 WHERE fiscal_quarter IN ('2024-Q4','2024-Q3') GROUP BY 1,2 ORDER BY profit ASC;",
      columns: ["region", "category", "profit", "avg_discount"],
      previewRows: [
        { region: "West", category: "Technology", profit: -2840, avg_discount: 0.29 },
        { region: "Central", category: "Furniture", profit: 1230, avg_discount: 0.18 },
        { region: "South", category: "Office Supplies", profit: 1940, avg_discount: 0.12 },
      ],
      previewRowCount: 3,
      totalRowCount: 12,
      truncated: true,
    },
  ],
  evidenceArtifacts: [
    {
      id: "artifact-1",
      title: "Profit decline by quarter",
      kind: "evidence_table",
      description: "Grounded evidence table built from the quarterly rollup query.",
      sourceResultId: "qr_profit_by_quarter",
      stat: "18.4% QoQ",
    },
    {
      id: "artifact-2",
      title: "West Technology discount pressure",
      kind: "finding",
      description: "Cross-cut shows the steepest margin compression where average discount increased the most.",
      sourceResultId: "qr_driver_segments",
      stat: "+7 pts avg discount",
    },
    {
      id: "artifact-3",
      title: "Chart payload prepared",
      kind: "chart_payload",
      description: "Series payload ready for a quarter trend chart in a later chart renderer.",
      sourceResultId: "qr_profit_by_quarter",
    },
  ],
  sqlTrace: [
    {
      resultId: "qr_profit_by_quarter",
      goal: "Compare revenue and profit across recent quarters.",
      sql: "SELECT fiscal_quarter, SUM(sales) AS sales, SUM(profit) AS profit FROM working_hero_retail_v3 GROUP BY 1 ORDER BY 1 DESC;",
      status: "succeeded",
      targetTable: "working_hero_retail_v3",
      rowCount: 8,
      columns: ["fiscal_quarter", "sales", "profit"],
    },
    {
      resultId: "qr_driver_segments",
      goal: "Rank region-category combinations contributing to profit decline.",
      sql: "SELECT region, category, SUM(profit) AS profit, AVG(discount) AS avg_discount FROM working_hero_retail_v3 WHERE fiscal_quarter IN ('2024-Q4','2024-Q3') GROUP BY 1,2 ORDER BY profit ASC;",
      status: "succeeded",
      targetTable: "working_hero_retail_v3",
      rowCount: 12,
      columns: ["region", "category", "profit", "avg_discount"],
    },
  ],
  transformationHistory: [
    {
      version: 2,
      agent: "data_prep",
      action: "cast_date_columns",
      description: "Normalized `order_date` and `ship_date` into DuckDB date types.",
      sourceTableName: "working_hero_retail_v1",
      targetTableName: "working_hero_retail_v2",
    },
    {
      version: 3,
      agent: "data_prep",
      action: "create_derived_column",
      description: "Derived `fiscal_quarter` from `order_date` to support period comparison.",
      sourceTableName: "working_hero_retail_v2",
      targetTableName: "working_hero_retail_v3",
    },
  ],
  handoffHistory: [
    {
      fromAgent: "router",
      toAgent: "analysis",
      reason: "Question asks for drivers of change and investigation priorities, not heavy remediation.",
      turnIndex: 1,
      evidenceRefs: [],
    },
    {
      fromAgent: "analysis",
      toAgent: "data_prep",
      reason: "Needed normalized time fields before quarter comparison could be trusted.",
      turnIndex: 2,
      evidenceRefs: [],
    },
    {
      fromAgent: "data_prep",
      toAgent: "analysis",
      reason: "Working dataset is now ready for quarter-over-quarter analysis.",
      turnIndex: 3,
      evidenceRefs: ["qr_profit_by_quarter"],
    },
  ],
  conversation: [
    {
      id: "msg-1",
      role: "user",
      createdAt: "11:02",
      content:
        "Why did profit decline last quarter, what are the main drivers, and where should we investigate first?",
    },
    {
      id: "msg-2",
      role: "assistant",
      agent: "router",
      createdAt: "11:02",
      content:
        "I’m handing this to the Analysis Agent first. The request is diagnostic, and we already have enough dataset context to start with grounded comparisons before deciding if data prep is needed.",
      artifacts: [
        {
          id: "handoff-router-analysis",
          title: "Initial handoff recorded",
          kind: "finding",
          description: "Router assigned initial ownership to Analysis Agent.",
        },
      ],
    },
    {
      id: "msg-3",
      role: "assistant",
      agent: "data_prep",
      createdAt: "11:05",
      content:
        "I normalized the date fields and added a fiscal quarter column so quarter comparisons run against an explicit working table version instead of inferring periods on the fly.",
      artifacts: [
        {
          id: "artifact-transform-v3",
          title: "Working dataset v3 created",
          kind: "evidence_table",
          description: "Transformation history updated with date normalization and fiscal quarter derivation.",
          stat: "v3",
        },
      ],
    },
    {
      id: "msg-4",
      role: "assistant",
      agent: "analysis",
      createdAt: "11:08",
      content:
        "The current picture is consistent: profit fell faster than sales, and the sharpest deterioration sits in West-region Technology where discounting increased materially. I’d investigate pricing discipline and product mix there first, then validate whether Furniture weakness is structural or seasonal.",
      tables: [
        {
          resultId: "qr_profit_by_quarter",
          title: "Quarterly profit trend",
          goal: "Compare revenue and profit across recent quarters.",
          sql: "SELECT fiscal_quarter, SUM(sales) AS sales, SUM(profit) AS profit FROM working_hero_retail_v3 GROUP BY 1 ORDER BY 1 DESC;",
          columns: ["fiscal_quarter", "sales", "profit"],
          previewRows: [
            { fiscal_quarter: "2024-Q4", sales: 185420, profit: 16420 },
            { fiscal_quarter: "2024-Q3", sales: 194990, profit: 20130 },
            { fiscal_quarter: "2024-Q2", sales: 187230, profit: 19840 },
          ],
          previewRowCount: 3,
          totalRowCount: 8,
          truncated: true,
        },
      ],
      artifacts: [
        {
          id: "artifact-west-tech",
          title: "Primary driver isolated",
          kind: "finding",
          description: "West Technology accounts for the largest absolute profit deterioration.",
          sourceResultId: "qr_driver_segments",
          stat: "-2.8k profit",
        },
      ],
      insights: [
        "Profit decline outpaced revenue decline, indicating margin pressure rather than demand collapse alone.",
        "Average discount rose most sharply in the same slice showing the deepest profit deterioration.",
      ],
    },
  ],
};

function cloneWorkspace(workspace: WorkspaceViewModel): WorkspaceViewModel {
  return structuredClone(workspace);
}

export function createMockWorkspaceCollection(): Record<string, WorkspaceViewModel> {
  const primary = cloneWorkspace(workspaceMock);

  const regional = cloneWorkspace(workspaceMock);
  regional.session = {
    id: "session-region-dive",
    title: "Regional variance check",
    datasetName: "hero_retail.csv",
    lastUpdated: "Yesterday",
    unread: true,
  };
  regional.activeAgent = "analysis";
  regional.candidateConclusion =
    "Regional variance still appears concentrated in the West, but Central Furniture needs a second-pass comparison before treating it as noise.";
  regional.insightSummaries = [
    "West remains the weakest region on absolute profit change.",
    "Central Furniture softened, but not enough to dominate the quarter decline.",
    "South is comparatively stable after adjusting for discount mix.",
  ];
  regional.conversation = [
    {
      id: "msg-region-1",
      role: "user",
      createdAt: "09:14",
      content: "Which regions are actually driving the profit decline?",
    },
    {
      id: "msg-region-2",
      role: "assistant",
      agent: "analysis",
      createdAt: "09:15",
      content:
        "The region split is not evenly distributed. West drives the largest absolute deterioration, while Central weakness is narrower and mostly isolated to Furniture.",
      tables: [regional.queryResults[1]],
      artifacts: [regional.evidenceArtifacts[1]],
      insights: [
        "West contributes the largest absolute negative swing.",
        "Central is a secondary effect rather than the primary driver.",
      ],
    },
  ];

  const prep = cloneWorkspace(workspaceMock);
  prep.session = {
    id: "session-ops-cleanup",
    title: "Data prep for returns analysis",
    datasetName: "ops_returns.csv",
    lastUpdated: "Mar 28",
  };
  prep.dataset = {
    ...prep.dataset,
    fileName: "ops_returns.csv",
    sourceTableName: "source_ops_returns",
    workingTableName: "working_ops_returns_v2",
    workingTableVersion: 2,
    rowCount: 8421,
    columnCount: 12,
  };
  prep.activeAgent = "data_prep";
  prep.candidateConclusion =
    "Returns analysis is blocked on column normalization and null-handling before reliable comparisons can run.";
  prep.insightSummaries = [
    "Return date parsing is incomplete across one imported batch.",
    "Reason-code normalization is still pending.",
    "Working table v2 is usable for profiling, not yet for full analysis.",
  ];
  prep.conversation = [
    {
      id: "msg-prep-1",
      role: "user",
      createdAt: "14:20",
      content: "Can we get the returns dataset ready for analysis?",
    },
    {
      id: "msg-prep-2",
      role: "assistant",
      agent: "data_prep",
      createdAt: "14:22",
      content:
        "I’ve profiled the dataset and the immediate blockers are date normalization plus reason-code cleanup. I would hold off on comparative analysis until those are resolved in the working table.",
      artifacts: [
        {
          id: "artifact-prep-blocker",
          title: "Preparation blockers logged",
          kind: "finding",
          description: "Date parsing and reason-code cleanup are required before reliable analysis.",
          stat: "2 blockers",
        },
      ],
    },
  ];

  const sessions = [primary.session, regional.session, prep.session];

  primary.sessions = sessions;
  regional.sessions = sessions;
  prep.sessions = sessions;

  return {
    [primary.session.id]: primary,
    [regional.session.id]: regional,
    [prep.session.id]: prep,
  };
}
