import os
import sys
from typing import Dict, Any, Optional
from langchain_core.tools import tool
from dotenv import load_dotenv

load_dotenv()

from ..tools.TBI_caculate import TBICalculator, get_TBI_data
from ..tools.trading_caculate import get_trading_data
from ..tools.search_rag import rag_query


@tool
def calculate_tbi_indicators(full_name: str, birthday: str, current_date: Optional[str] = None) -> Dict[str, Any]:
    """
    Tính toán các chỉ số TBI (Trading Behavior Intelligence) dựa trên tên và ngày sinh.
    
    Args:
        full_name: Tên đầy đủ của người dùng
        birthday: Ngày sinh theo định dạng DD/MM/YYYY
        current_date: Ngày hiện tại (tùy chọn)
    
    Returns:
        Dict chứa các chỉ số TBI đã tính toán
    """
    try:
        # Sử dụng get_TBI_data function
        tbi_data = get_TBI_data(
            question="Tính toán chỉ số TBI",
            dob=birthday,
            name=full_name
        )
        
        results = tbi_data
        
        return {
            "success": True,
            "data": results,
            "message": "TBI indicators calculated successfully"
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "message": "Failed to calculate TBI indicators"
        }


@tool
def get_trading_analysis(account_number: str) -> Dict[str, Any]:
    """
    Lấy phân tích dữ liệu giao dịch từ API trading.
    
    Args:
        account_number: Số tài khoản giao dịch
    
    Returns:
        Dict chứa dữ liệu phân tích giao dịch
    """
    try:
        # Use get_trading_data function
        config = {
            "account_number": account_number,
            "url": os.getenv("TRADING_ANALYZE_URL", "http://localhost:8080/analyze_trading")
        }
        
        trading_data = get_trading_data(config)
        
        return {
            "success": True,
            "data": trading_data,
            "message": "Trading data retrieved successfully"
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "message": "Failed to retrieve trading data"
        }


@tool
def search_knowledge_base(question: str, top_n: int = 10, score_threshold: float = 0.3) -> Dict[str, Any]:
    """
    Tìm kiếm thông tin trong knowledge base bằng RAG.
    
    Args:
        question: Câu hỏi cần tìm kiếm
        top_n: Số lượng kết quả trả về tối đa
        score_threshold: Ngưỡng điểm số tối thiểu
    
    Returns:
        Dict chứa kết quả tìm kiếm
    """
    try:
        # Sử dụng rag_query thực tế
        contexts = rag_query(
            question=question,
            top_n=top_n,
            score_threshold=score_threshold,
            include_full_details=True
        )
        
        return {
            "success": True,
            "data": contexts,
            "message": f"Knowledge base search completed successfully. Found {len(contexts)} results."
        }
    except Exception as e:
        return {
            "success": False,
            "data": [],
            "message": f"Knowledge base search failed: {str(e)}",
            "error": str(e)
        }


# Danh sách tất cả tools để sử dụng trong agent
ALL_TOOLS = [
    calculate_tbi_indicators,
    get_trading_analysis,
    search_knowledge_base
]