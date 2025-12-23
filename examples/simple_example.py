"""
=============================================================================
動態編碼系統 (Dynamic Coding System) - 簡單範例教學
=============================================================================

這個範例將幫助你理解這個專案的核心概念：
1. Pydantic 模型 - 如何定義和驗證資料結構
2. Agent 代理 - 如何定義 AI 代理
3. Task 任務 - 如何創建和傳遞任務參數
4. 系統流程 - 整個系統如何運作

讓我們一步一步來學習！
"""

# =============================================================================
# 第一部分：Pydantic 模型 (資料結構定義)
# =============================================================================
"""
Pydantic 是一個資料驗證庫，用於定義具有自動驗證功能的資料類別。
在這個專案中，我們用它來定義程式碼模組和系統架構的結構。
"""

from pydantic import BaseModel, Field, field_validator
from typing import List, Optional
from enum import Enum


# --- 範例 1: 簡單的 Enum 定義 ---
class Priority(str, Enum):
    """
    優先級枚舉 - 定義模組的建構順序

    使用場景：決定哪些模組應該先被生成
    - CRITICAL: 基礎模組（如 models）必須最先建構
    - HIGH: 服務層模組
    - MEDIUM: API 層模組
    - LOW: 工具類模組
    """
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


# --- 範例 2: 基本的 Pydantic 模型 ---
class SimpleCodeFile(BaseModel):
    """
    簡化版的程式碼文件模型

    這個類別展示了如何用 Pydantic 定義一個程式碼模組的規格：
    - Field() 用於定義欄位的描述和驗證規則
    - field_validator 用於自定義驗證邏輯
    """

    # 基本欄位定義
    filename: str = Field(
        ...,  # ... 表示這是必填欄位
        description="檔案名稱，例如 'models/user.py'"
    )

    purpose: str = Field(
        ...,
        description="這個模組的用途說明"
    )

    # 帶預設值的欄位
    classes: List[str] = Field(
        default_factory=list,  # 預設為空列表
        description="需要實作的類別名稱列表"
    )

    functions: List[str] = Field(
        default_factory=list,
        description="需要實作的函數名稱列表"
    )

    # 帶驗證規則的欄位
    priority: Priority = Field(
        default=Priority.MEDIUM,
        description="建構優先級"
    )

    # 使用驗證器確保資料正確性
    @field_validator('filename')
    @classmethod
    def validate_filename(cls, v: str) -> str:
        """
        驗證檔案名稱必須以 .py 結尾

        參數:
            v: 傳入的檔案名稱字串

        回傳:
            驗證通過後的檔案名稱

        例外:
            ValueError: 如果檔案名稱不符合規則
        """
        if not v.endswith('.py'):
            raise ValueError("檔案名稱必須以 .py 結尾")
        return v


# --- 範例 3: 巢狀模型（模型包含模型）---
class SimpleArchitecture(BaseModel):
    """
    簡化版的系統架構模型

    展示如何在一個模型中包含另一個模型的列表
    """
    project_name: str = Field(..., description="專案名稱")
    description: str = Field(..., description="專案描述")

    # 包含多個 SimpleCodeFile 的列表
    modules: List[SimpleCodeFile] = Field(
        ...,
        min_length=1,  # 至少要有一個模組
        description="所有程式碼模組的列表"
    )

    # 驗證器：確保沒有重複的檔案名稱
    @field_validator('modules')
    @classmethod
    def validate_no_duplicates(cls, v: List[SimpleCodeFile]) -> List[SimpleCodeFile]:
        """確保沒有重複的檔案名稱"""
        filenames = [m.filename for m in v]
        if len(filenames) != len(set(filenames)):
            raise ValueError("發現重複的檔案名稱！")
        return v

    # 自定義方法
    def get_sorted_modules(self) -> List[SimpleCodeFile]:
        """
        按優先級排序模組

        回傳:
            排序後的模組列表（CRITICAL 優先）
        """
        priority_order = {
            Priority.CRITICAL: 0,
            Priority.HIGH: 1,
            Priority.MEDIUM: 2,
            Priority.LOW: 3
        }
        return sorted(self.modules, key=lambda m: priority_order[m.priority])


# =============================================================================
# 第二部分：展示模型的使用方式
# =============================================================================

def demo_pydantic_models():
    """
    示範如何使用 Pydantic 模型
    """
    print("=" * 60)
    print("🔹 Pydantic 模型示範")
    print("=" * 60)

    # 創建單一模組
    user_model = SimpleCodeFile(
        filename="models/user.py",
        purpose="定義使用者資料模型",
        classes=["User", "UserProfile"],
        functions=["create_user", "validate_email"],
        priority=Priority.CRITICAL
    )

    print(f"\n📄 創建的模組：")
    print(f"   檔案名稱: {user_model.filename}")
    print(f"   用途: {user_model.purpose}")
    print(f"   類別: {user_model.classes}")
    print(f"   優先級: {user_model.priority.value}")

    # 創建完整架構
    architecture = SimpleArchitecture(
        project_name="使用者管理系統",
        description="一個簡單的使用者管理 API",
        modules=[
            SimpleCodeFile(
                filename="models/user.py",
                purpose="使用者資料模型",
                classes=["User"],
                priority=Priority.CRITICAL
            ),
            SimpleCodeFile(
                filename="services/user_service.py",
                purpose="使用者業務邏輯",
                functions=["get_user", "update_user"],
                priority=Priority.HIGH
            ),
            SimpleCodeFile(
                filename="api/routes.py",
                purpose="API 路由定義",
                functions=["user_routes"],
                priority=Priority.MEDIUM
            )
        ]
    )

    print(f"\n🏗️  創建的架構：")
    print(f"   專案名稱: {architecture.project_name}")
    print(f"   模組數量: {len(architecture.modules)}")

    print(f"\n📋 按優先級排序的模組：")
    for i, module in enumerate(architecture.get_sorted_modules(), 1):
        print(f"   {i}. [{module.priority.value}] {module.filename}")

    # 展示驗證功能
    print(f"\n⚠️  驗證功能示範：")
    try:
        # 這會失敗，因為檔案名稱不是 .py
        invalid_module = SimpleCodeFile(
            filename="models/user.txt",  # 錯誤！
            purpose="測試"
        )
    except ValueError as e:
        print(f"   驗證失敗: {e}")

    return architecture


# =============================================================================
# 第三部分：理解任務 (Task) 和上下文傳遞
# =============================================================================
"""
在 CrewAI 中，Task（任務）是代理執行工作的基本單位。
任務之間可以透過 'context' 參數傳遞上下文資訊。

以下是一個簡化的示範：
"""

class SimpleTask:
    """
    簡化版的 Task 類別（模擬 CrewAI 的 Task）

    用於理解任務如何攜帶資訊和傳遞上下文
    """

    def __init__(
        self,
        description: str,
        expected_output: str,
        agent_name: str,
        context: List['SimpleTask'] = None
    ):
        """
        初始化任務

        參數:
            description: 任務描述（告訴代理要做什麼）
            expected_output: 期望的輸出格式
            agent_name: 負責執行的代理名稱
            context: 依賴的前置任務列表（用於傳遞上下文）
        """
        self.description = description
        self.expected_output = expected_output
        self.agent_name = agent_name
        self.context = context or []
        self.output = None  # 任務完成後的輸出

    def execute(self) -> str:
        """
        模擬任務執行

        在真實的 CrewAI 中，這裡會調用 LLM 來執行任務
        """
        # 收集上下文資訊
        context_info = ""
        if self.context:
            context_outputs = [t.output for t in self.context if t.output]
            context_info = f"\n基於前置任務的輸出: {context_outputs}"

        # 模擬輸出
        self.output = f"[{self.agent_name}] 完成: {self.expected_output}{context_info}"
        return self.output


def demo_task_context():
    """
    示範任務之間如何傳遞上下文

    這模擬了專案中的實際流程：
    1. 架構師設計系統
    2. 開發者根據設計寫程式碼
    3. 審查者根據程式碼進行審查
    """
    print("\n" + "=" * 60)
    print("🔹 任務 (Task) 與上下文傳遞示範")
    print("=" * 60)

    # 任務 1: 設計模組（沒有前置任務）
    design_task = SimpleTask(
        description="設計使用者模組的類別和函數",
        expected_output="類別: User, UserProfile; 函數: create_user()",
        agent_name="軟體架構師"
    )
    design_task.execute()
    print(f"\n📐 任務 1 (設計):")
    print(f"   {design_task.output}")

    # 任務 2: 實作程式碼（依賴任務 1）
    code_task = SimpleTask(
        description="根據設計實作 Python 程式碼",
        expected_output="完整的 Python 模組程式碼",
        agent_name="後端開發者",
        context=[design_task]  # 傳入設計任務作為上下文
    )
    code_task.execute()
    print(f"\n💻 任務 2 (實作) - 依賴任務 1:")
    print(f"   {code_task.output}")

    # 任務 3: 審查程式碼（依賴任務 2）
    review_task = SimpleTask(
        description="審查程式碼品質和安全性",
        expected_output="程式碼審查報告",
        agent_name="程式碼審查者",
        context=[code_task]  # 傳入程式碼任務作為上下文
    )
    review_task.execute()
    print(f"\n🔍 任務 3 (審查) - 依賴任務 2:")
    print(f"   {review_task.output}")

    print(f"\n📝 上下文傳遞總結:")
    print(f"   設計 ──> 實作 ──> 審查")
    print(f"   每個任務都能看到前一個任務的輸出")


# =============================================================================
# 第四部分：理解代理 (Agent) 的概念
# =============================================================================
"""
在 CrewAI 中，Agent（代理）代表一個具有特定角色和能力的 AI 助手。
每個代理有自己的：
- role（角色）: 代理的專業領域
- goal（目標）: 代理要達成的目標
- backstory（背景）: 代理的經驗和性格
- llm（語言模型）: 使用的 AI 模型
"""

class SimpleAgent:
    """
    簡化版的 Agent 類別（模擬 CrewAI 的 Agent）
    """

    def __init__(
        self,
        role: str,
        goal: str,
        backstory: str,
        llm: str = "gpt-4o"
    ):
        """
        初始化代理

        參數:
            role: 代理的角色（如 "軟體架構師"）
            goal: 代理的目標
            backstory: 代理的背景故事
            llm: 使用的語言模型
        """
        self.role = role
        self.goal = goal
        self.backstory = backstory
        self.llm = llm

    def __repr__(self) -> str:
        return f"Agent(role='{self.role}', llm='{self.llm}')"


def demo_agents():
    """
    示範專案中使用的五個代理
    """
    print("\n" + "=" * 60)
    print("🔹 代理 (Agent) 概念示範")
    print("=" * 60)

    # 專案中的五個代理
    agents = [
        SimpleAgent(
            role="軟體架構師 (Software Architect)",
            goal="設計清晰、可擴展的系統架構",
            backstory="資深架構師，擅長將需求轉化為模組化設計",
            llm="gpt-4o"
        ),
        SimpleAgent(
            role="後端開發者 (Backend Developer)",
            goal="實作高品質的 Python 程式碼",
            backstory="經驗豐富的 Python 開發者",
            llm="claude-3-7-sonnet"
        ),
        SimpleAgent(
            role="程式碼審查者 (Code Reviewer)",
            goal="確保程式碼品質和安全性",
            backstory="安全專家，能發現潛在問題",
            llm="gpt-5.2"
        ),
        SimpleAgent(
            role="QA 工程師 (QA Engineer)",
            goal="撰寫全面的單元測試",
            backstory="測試專家，追求 100% 覆蓋率",
            llm="claude-3-7-sonnet"
        ),
        SimpleAgent(
            role="整合工程師 (Integration Engineer)",
            goal="創建系統整合文件",
            backstory="擅長將多個模組整合為完整系統",
            llm="gpt-4o-mini"
        )
    ]

    print("\n🤖 專案中的代理團隊：")
    for i, agent in enumerate(agents, 1):
        print(f"\n   {i}. {agent.role}")
        print(f"      目標: {agent.goal}")
        print(f"      模型: {agent.llm}")


# =============================================================================
# 第五部分：系統完整流程圖
# =============================================================================

def show_system_flow():
    """
    展示系統的完整執行流程
    """
    print("\n" + "=" * 60)
    print("🔹 系統完整流程")
    print("=" * 60)

    flow_diagram = """
    ┌─────────────────────────────────────────────────────────────┐
    │                    使用者輸入需求                            │
    │         (例如: "建立一個待辦事項管理 API")                   │
    └────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
    ┌─────────────────────────────────────────────────────────────┐
    │              階段 1: 架構規劃 (Phase 1)                      │
    │  ┌─────────────────────────────────────────────────────┐    │
    │  │  軟體架構師 Agent                                    │    │
    │  │  • 分析需求                                         │    │
    │  │  • 設計模組結構                                     │    │
    │  │  • 定義類別和函數                                   │    │
    │  │  • 輸出: SystemArchitecture (Pydantic 模型)         │    │
    │  └─────────────────────────────────────────────────────┘    │
    └────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
    ┌─────────────────────────────────────────────────────────────┐
    │              拓撲排序 (Topological Sort)                     │
    │         根據模組依賴關係決定建構順序                          │
    │         models → services → api                              │
    └────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
    ┌─────────────────────────────────────────────────────────────┐
    │              階段 2: 程式碼生成 (Phase 2)                    │
    │                                                              │
    │   ┌──────────────────────────────────────────────────────┐  │
    │   │  對每個模組執行以下迴圈:                              │  │
    │   │                                                       │  │
    │   │  ┌─────────────┐    ┌─────────────┐                  │  │
    │   │  │ 後端開發者   │───▶│ 程式碼審查者 │                  │  │
    │   │  │ 生成程式碼   │    │ 審查程式碼   │                  │  │
    │   │  └─────────────┘    └──────┬──────┘                  │  │
    │   │         ▲                   │                         │  │
    │   │         │                   ▼                         │  │
    │   │         │          需要重構? ─── 是 ───┐              │  │
    │   │         │              │                │              │  │
    │   │         │             否               │              │  │
    │   │         │              ▼                │              │  │
    │   │         └────────── 後端開發者 ◀────────┘              │  │
    │   │                    重構程式碼                          │  │
    │   │                        │                               │  │
    │   │                        ▼                               │  │
    │   │               ┌─────────────┐                         │  │
    │   │               │ QA 工程師   │                         │  │
    │   │               │ 撰寫測試    │                         │  │
    │   │               └─────────────┘                         │  │
    │   └──────────────────────────────────────────────────────┘  │
    │                                                              │
    │   ┌─────────────────────────────────────────────────────┐   │
    │   │  整合工程師                                          │   │
    │   │  • 創建 main.py                                     │   │
    │   │  • 創建 requirements.txt                            │   │
    │   └─────────────────────────────────────────────────────┘   │
    └────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
    ┌─────────────────────────────────────────────────────────────┐
    │                      輸出目錄                                │
    │  output/                                                     │
    │  ├── models/user.py                                         │
    │  ├── services/user_service.py                               │
    │  ├── api/routes.py                                          │
    │  ├── tests/                                                 │
    │  ├── reviews/          # 審查報告                            │
    │  ├── main.py                                                │
    │  └── requirements.txt                                       │
    └─────────────────────────────────────────────────────────────┘
    """
    print(flow_diagram)


# =============================================================================
# 第六部分：關鍵程式碼片段解說
# =============================================================================

def show_key_code_patterns():
    """
    展示專案中的關鍵程式碼模式
    """
    print("\n" + "=" * 60)
    print("🔹 關鍵程式碼模式解說")
    print("=" * 60)

    patterns = """

    1️⃣ CrewAI Agent 定義模式 (crew.py:46-86)
    ─────────────────────────────────────────
    @agent
    def software_architect(self) -> Agent:
        return Agent(
            config=self.agents_config['software_architect'],
            verbose=True
        )

    解說: @agent 裝飾器告訴 CrewAI 這是一個代理定義。
         config 從 YAML 檔案載入代理的角色、目標、背景等設定。


    2️⃣ 動態任務創建模式 (crew.py:104-158)
    ─────────────────────────────────────────
    def create_code_task(self, module: CodeFile, context_tasks: List[Task] = None) -> Task:
        task = Task(
            description=f"實作模組: {module.filename}...",
            expected_output=f"完整的 Python 程式碼",
            agent=self.backend_developer(),
            context=context_tasks if context_tasks else []
        )
        return task

    解說: 參數傳遞流程
         module (CodeFile) → 從 SystemArchitecture 取得模組規格
         context_tasks (List[Task]) → 依賴的前置任務，用於傳遞上下文


    3️⃣ Pydantic 結構化輸出 (crew.py:97-98)
    ─────────────────────────────────────────
    Task(
        config=self.tasks_config['architecture_planning'],
        output_pydantic=SystemArchitecture  # 關鍵！
    )

    解說: output_pydantic 參數強制 LLM 輸出符合 Pydantic 模型的 JSON。
         這確保了輸出的結構正確性，可以直接轉換為 Python 物件。


    4️⃣ 取得結構化輸出 (crew.py:332)
    ─────────────────────────────────────────
    result = planning_crew.kickoff(inputs={'requirements': requirements})
    architecture: SystemArchitecture = result.pydantic

    解說: kickoff() 執行任務後，透過 result.pydantic 取得轉換後的物件。


    5️⃣ 審查迴圈模式 (crew.py:398-448)
    ─────────────────────────────────────────
    while refactor_attempt <= MAX_REFACTOR_ATTEMPTS:
        review_task = self.create_review_task(module, current_code_task, attempt)
        # 執行審查...

        if review_result.requires_refactoring:
            refactor_task = self.create_refactor_task(...)
            current_code_task = refactor_task  # 更新為重構後的任務
        else:
            break  # 審查通過，結束迴圈

    解說: 這是「審查-重構」的迴圈機制。
         如果審查發現嚴重問題，會觸發重構，最多嘗試 2 次。
    """
    print(patterns)


# =============================================================================
# 主程式
# =============================================================================

if __name__ == "__main__":
    print("\n" + "🎯" * 30)
    print("\n   動態編碼系統 (Dynamic Coding System)")
    print("   互動式教學範例")
    print("\n" + "🎯" * 30)

    # 執行所有示範
    demo_pydantic_models()
    demo_task_context()
    demo_agents()
    show_system_flow()
    show_key_code_patterns()

    # 總結
    print("\n" + "=" * 60)
    print("📚 學習總結")
    print("=" * 60)

    summary = """
    這個專案的核心概念：

    1. Pydantic 模型 (models.py)
       • 用於定義資料結構和驗證
       • CodeFile: 單一模組的規格
       • SystemArchitecture: 整個系統的設計
       • CodeReviewResult: 審查結果

    2. Agent 代理 (crew.py)
       • 軟體架構師: 設計系統架構
       • 後端開發者: 實作程式碼
       • 程式碼審查者: 審查品質
       • QA 工程師: 撰寫測試
       • 整合工程師: 整合系統

    3. Task 任務創建
       • 動態創建: 根據架構設計動態產生任務
       • context 參數: 傳遞前置任務的輸出
       • output_pydantic: 強制結構化輸出

    4. 兩階段執行
       • Phase 1: 架構規劃 → 輸出 SystemArchitecture
       • Phase 2: 程式碼生成 → 動態創建任務並執行

    5. 審查迴圈
       • 生成 → 審查 → 重構（如需要） → 測試
       • 最多重構 2 次

    想要實際運行系統，請執行：
       cd dynamic-coding-system
       pip install -e .
       dcs
    """
    print(summary)
