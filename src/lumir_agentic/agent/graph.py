import json
import os
from typing import Dict, Any, List, Optional
from langchain_openai import ChatOpenAI
from langchain.schema import  SystemMessage

from .states import LumirAgentState, ConversationMessage, ToolCall, ReasoningStep, Plan
from .prompts import (
    reasoning_prompt, 
    planning_prompt,
    response_generation_prompt
)
from .tools import ALL_TOOLS, calculate_tbi_indicators, get_trading_analysis, search_knowledge_base
from ..utils.logger import logger


class LumirAgent:
    def __init__(self, model_name: str, api_key: str, base_url: str, temperature: float = 0.7):
        """Initialize Lumir Agent with single orchestrating architecture"""
        self.llm = ChatOpenAI(
            model=model_name,
            api_key=api_key,
            base_url=base_url,
            temperature=temperature
        )
        
        # Available tools mapping
        self.tools = {
            "search_knowledge_base": search_knowledge_base,
            "get_trading_analysis": get_trading_analysis,
            "calculate_tbi_indicators": calculate_tbi_indicators
        }
        
        self.tool_descriptions = [
            "search_knowledge_base: Tìm kiếm thông tin từ knowledge base",
            "get_trading_analysis: Phân tích dữ liệu trading lịch sử (cần account_number)",
            "calculate_tbi_indicators: Tính toán các chỉ số TBI cá nhân"
        ]
        
        # Track tools used in last execution
        self.last_tools_used = []
        self.last_tool_results = []

    def reasoning_step(self, user_question: str, conversation_history: str = "", user_profile: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Perform reasoning about the user question"""
        logger.reasoning_start()
        
        # Debug log for user_profile
        prompt = reasoning_prompt(user_question, conversation_history, user_profile)
        messages = [SystemMessage(content=prompt)]
        
        try:
            response = self.llm.invoke(messages)
            reasoning_result = json.loads(response.content)
            logger.reasoning_complete(reasoning_result.get('strategy', 'Unknown'))
            return reasoning_result
        except Exception as e:
            logger.error(f"[REASONING] Lỗi: {str(e)}")
            raise Exception(f"Reasoning failed: {str(e)}")

    def planning_step(self, user_question: str, reasoning_result: Dict[str, Any], user_profile: Optional[Dict[str, Any]] = None) -> Plan:
        """Create execution plan based on reasoning"""
        logger.planning_start()
        
        prompt = planning_prompt(user_question, str(reasoning_result), self.tool_descriptions, user_profile)
        messages = [SystemMessage(content=prompt)]
        
        try:
            response = self.llm.invoke(messages)
            plan_data = json.loads(response.content)
            
            # Validate required fields
            if "goal" not in plan_data:
                raise ValueError("Missing required field 'goal' in plan data")
            if "steps" not in plan_data:
                raise ValueError("Missing required field 'steps' in plan data")
            if "tools_needed" not in plan_data:
                raise ValueError("Missing required field 'tools_needed' in plan data")
            
            plan = Plan(
                goal=plan_data["goal"],
                steps=[
                    ReasoningStep(
                        step=step["step"] if "step" in step else "",
                        reasoning=step["reasoning"] if "reasoning" in step else "",
                        action=step["action"] if "action" in step else "direct_response"
                    ) for step in plan_data["steps"]
                ],
                tools_needed=plan_data["tools_needed"]
            )
            
            logger.planning_complete(len(plan.steps), len(plan.tools_needed))
            return plan
            
        except Exception as e:
            logger.error(f"[PLANNING] Lỗi: {str(e)}")
            # No fallback - let the error propagate
            raise Exception(f"Planning failed: {str(e)}")

    def execute_tool(self, tool_name: str, parameters: Dict[str, Any], context: str) -> ToolCall:
        """Execute a specific tool"""
        logger.tool_start(tool_name)
        
        tool_call = ToolCall(
            tool_name=tool_name,
            parameters=parameters,
            success=False
        )
        
        try:
            if tool_name in self.tools:
                tool_func = self.tools[tool_name]
                
                # Execute tool based on its signature with Vietnamese guidance for missing parameters
                if tool_name == "search_knowledge_base":
                    query = parameters.get("query")
                    if not query:
                        tool_call.result = (
                            "Thiếu tham số 'query' cho search_knowledge_base. Vui lòng mô tả rõ câu hỏi để tìm kiếm chính xác."
                        )
                        logger.tool_error(tool_name, tool_call.result)
                        return tool_call
                    result = tool_func.invoke({"question": query})
                elif tool_name == "get_trading_analysis":
                    acc = parameters.get("account_number")
                    if not acc:
                        tool_call.result = (
                            "Không thể phân tích trading do thiếu 'account_number'. Vui lòng cung cấp số tài khoản hoặc các chỉ số cơ bản (win_rate, profit_factor, max_drawdown, net_profit, risk/reward)."
                        )
                        logger.tool_error(tool_name, tool_call.result)
                        return tool_call
                    result = tool_func.invoke({"account_number": acc})
                elif tool_name == "calculate_tbi_indicators":
                    full_name = parameters.get("full_name")
                    birthday = parameters.get("birthday")
                    if not full_name or not birthday:
                        tool_call.result = (
                            "Không thể tính chỉ số TBI vì thiếu 'full_name' hoặc 'birthday'. Vui lòng cung cấp đầy đủ họ tên và ngày sinh (định dạng dd/mm/yyyy)."
                        )
                        logger.tool_error(tool_name, tool_call.result)
                        return tool_call
                    # If birthday looks like ISO (yyyy-mm-dd), ask user to reformat
                    if isinstance(birthday, str) and "-" in birthday:
                        parts = birthday.split("-")
                        if len(parts) == 3 and len(parts[0]) == 4:
                            tool_call.result = (
                                "Ngày sinh hiện tại ở định dạng yyyy-mm-dd. Vui lòng chuyển sang dd/mm/yyyy để tính toán chính xác."
                            )
                            logger.tool_error(tool_name, tool_call.result)
                            return tool_call
                    result = tool_func.invoke({
                        "full_name": full_name,
                        "birthday": birthday
                    })
                else:
                    result = tool_func.invoke(parameters)
                
                tool_call.result = str(result)
                tool_call.success = True
                logger.tool_complete(tool_name)
                
            else:
                tool_call.result = f"Tool {tool_name} không tồn tại"
                logger.tool_error(tool_name, f"Tool {tool_name} không tồn tại")
                
        except Exception as e:
            tool_call.result = f"Lỗi khi thực hiện {tool_name}: {str(e)}"
            logger.tool_error(tool_name, str(e))
        
        return tool_call

    def execute_plan(self, plan: Plan, user_question: str, user_profile: Optional[Dict[str, Any]] = None) -> List[ToolCall]:
        """Execute the plan and collect tool results"""
        logger.execution_start()
        
        tool_calls = []
        valid_tools = ["search_knowledge_base", "get_trading_analysis", "calculate_tbi_indicators"]
        
        for step in plan.steps:
            if step.action and step.action != "direct_response":
                # Only execute valid tools
                if step.action in valid_tools:
                    logger.tool_start(step.action)
                    parameters = self._extract_tool_parameters(step, user_question, user_profile)
                    tool_call = self.execute_tool(step.action, parameters, user_question)
                    tool_calls.append(tool_call)
                    if tool_call.success:
                        logger.tool_complete(step.action)
                    else:
                        logger.tool_error(step.action, tool_call.result)
                else:
                    logger.tool_error(step.action, f"Tool {step.action} không tồn tại")
        
        # If no tools needed, create a direct response tool call
        if not tool_calls:
            tool_calls.append(ToolCall(
                tool_name="direct_response",
                parameters={"question": user_question},
                result="Trả lời trực tiếp dựa trên kiến thức có sẵn",
                success=True
            ))
        
        logger.execution_complete(len(tool_calls))
        return tool_calls

    def _extract_tool_parameters(self, step: ReasoningStep, user_question: str, user_profile: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Extract parameters for tool execution from reasoning step without fabricating defaults.
        Use provided user_profile when available; otherwise return empty to trigger guidance."""
        if step.action == "search_knowledge_base":
            return {"query": user_question}
        elif step.action == "get_trading_analysis":
            if user_profile and user_profile.get("account_number"):
                return {"account_number": user_profile.get("account_number")}
            return {}
        elif step.action == "calculate_tbi_indicators":
            if user_profile and user_profile.get("full_name") and user_profile.get("birthday"):
                return {"full_name": user_profile.get("full_name"), "birthday": user_profile.get("birthday")}
            return {}
        else:
            return {}

    async def generate_response_stream(self, user_question: str, conversation_history: str, 
                                     tool_results: List[ToolCall], reasoning: str, language: str = "english", user_profile: Optional[Dict[str, Any]] = None):
        """Generate streaming response"""
        logger.response_start()
        
        try:
            prompt = response_generation_prompt(
                user_question=user_question,
                conversation_history=conversation_history,
                tool_results=tool_results,
                reasoning=reasoning,
                language=language,
                user_profile=user_profile
            )
            
            messages = [SystemMessage(content=prompt)]
            
            # Use streaming from LangChain
            async for chunk in self.llm.astream(messages):
                if chunk.content:
                    yield {"type": "content", "content": chunk.content}
            
            logger.response_complete()
            
        except Exception as e:
            logger.error(f"[RESPONSE] Streaming error: {str(e)}")
            yield {"type": "error", "content": f"Lỗi tạo phản hồi: {str(e)}"}

    def generate_response(self, user_question: str, conversation_history: str, 
                         tool_results: List[ToolCall], reasoning: str, language: str = "english", user_profile: Optional[Dict[str, Any]] = None) -> str:
        """Generate final response based on all collected information"""
        logger.response_start()
        
        # Log tool results for debugging
        for tc in tool_results:
            if tc.success:
                result_preview = str(tc.result)[:200] + "..." if len(str(tc.result)) > 200 else str(tc.result)
                logger.tool_result(tc.tool_name, result_preview)
            else:
                logger.tool_error(tc.tool_name, tc.result)
        
        # Include both success and guidance/error messages
        tool_results_text = [f"{tc.tool_name} - {'success' if tc.success else 'failed'}: {tc.result}" for tc in tool_results]
        
        prompt = response_generation_prompt(
            user_question, 
            conversation_history, 
            tool_results_text, 
            reasoning,
            language,
            user_profile
        )
        
        messages = [SystemMessage(content=prompt)]
        
        try:
            response = self.llm.invoke(messages)
            logger.response_complete()
            return response.content
        except Exception as e:
            logger.error(f"[RESPONSE] Lỗi: {str(e)}")
            return "Xin lỗi, tôi gặp khó khăn trong việc tạo câu trả lời. Vui lòng thử lại."

    def run(self, user_question: str, conversation_history: str = "", user_profile: Dict[str, Any] = None) -> str:
        """Main execution method for the orchestrating agent"""
        logger.agent_start("Lumir Agent processing")
        self.last_tool_results = []
        
        try:
            # Step 1: Reasoning
            reasoning_result = self.reasoning_step(user_question, conversation_history, user_profile)
            
            # Step 2: Planning
            plan = self.planning_step(user_question, reasoning_result, user_profile)
            
            # Step 3: Tool Execution
            tool_calls = self.execute_plan(plan, user_question, user_profile)
            
            # Track tools used
            self.last_tools_used = [call.tool_name for call in tool_calls if call.success]
            self.last_tool_results = [{"tool": call.tool_name, "result": call.result} for call in tool_calls if call.success]
            
            # Step 4: Response Generation
            # Determine response language - no fallback
            if not user_profile or "language" not in user_profile:
                raise ValueError("User profile with language field is required")
            
            lang = user_profile["language"].strip().lower()
            # simple normalization
            if lang in ["vi", "vn", "vietnamese", "tiếng việt"]:
                target_language = "vietnamese"
            elif lang in ["en", "english"]:
                target_language = "english"
            else:
                raise ValueError(f"Unsupported language: {lang}")

            final_response = self.generate_response(
                user_question, 
                conversation_history, 
                tool_calls, 
                str(reasoning_result),
                language=target_language,
                user_profile=user_profile
            )
            
            logger.agent_complete("Lumir Agent processing")
            return final_response
            
        except Exception as e:
            logger.error(f"[LUMIR] Lỗi: {str(e)}")
            return f"Xin lỗi, đã xảy ra lỗi: {str(e)}"

    async def run_stream(self, user_question: str, conversation_history: str = "", user_profile: Dict[str, Any] = None):
        """Streaming version of the main execution method"""
        logger.agent_start("Lumir Agent streaming processing")
        self.last_tool_results = []
        
        try:
            # Yield status updates during processing
            yield {"type": "status", "content": "🧠 Đang phân tích câu hỏi..."}
            
            # Step 1: Reasoning
            reasoning_result = self.reasoning_step(user_question, conversation_history, user_profile)
            yield {"type": "status", "content": "📋 Đang lập kế hoạch..."}
            
            # Step 2: Planning
            plan = self.planning_step(user_question, reasoning_result, user_profile)
            
            # Step 3: Tool Execution
            if plan.tools_needed:
                yield {"type": "status", "content": f"🔧 Đang thực hiện {len(plan.tools_needed)} công cụ..."}
            
            tool_calls = self.execute_plan(plan, user_question, user_profile)
            
            # Track tools used
            self.last_tools_used = [call.tool_name for call in tool_calls if call.success]
            self.last_tool_results = [{"tool": call.tool_name, "result": call.result} for call in tool_calls if call.success]
            
            yield {"type": "status", "content": "✍️ Đang tạo phản hồi..."}
            
            # Step 4: Response Generation with streaming
            # Determine response language
            if not user_profile or "language" not in user_profile:
                raise ValueError("User profile with language field is required")
            
            lang = user_profile["language"].strip().lower()
            if lang in ["vi", "vn", "vietnamese", "tiếng việt"]:
                target_language = "vietnamese"
            elif lang in ["en", "english"]:
                target_language = "english"
            else:
                raise ValueError(f"Unsupported language: {lang}")

            # Stream the final response generation
            async for chunk in self.generate_response_stream(
                user_question, 
                conversation_history, 
                tool_calls, 
                str(reasoning_result),
                language=target_language,
                user_profile=user_profile
            ):
                yield chunk
            
            logger.agent_complete("Lumir Agent streaming processing")
            
        except Exception as e:
            logger.error(f"[LUMIR] Streaming error: {str(e)}")
            yield {"type": "error", "content": f"Xin lỗi, đã xảy ra lỗi: {str(e)}"}