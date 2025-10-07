import requests
import pandas as pd
from typing import Dict, List, Any, Optional
from datetime import datetime
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from dotenv import load_dotenv
import os
load_dotenv()
BEQ_TRADING_HISTORY = os.getenv("BEQ_TRADING_HISTORY_URL", "https://ftmo-real-api.buso.asia/api/v1/trade-history")

class TradingRequest(BaseModel):
    account_number: str


app = FastAPI(title="Trading Analysis API", version="1.0.0")


class TradingAnalyzer:
    """Trading data analyzer for FTMO API"""
    
    def __init__(self, api_url: str = BEQ_TRADING_HISTORY):
        self.api_url = api_url
    
    def fetch_trading_data(self, account_number: str) -> Optional[List[Dict]]:
        """
        Fetch trading data from API
        
        Args:
            account_number: Account number to fetch data for
            
        Returns:
            List of trades or None if error
        """
        try:
            url = f"{self.api_url}?account_number={account_number}"
            response = requests.get(url)
            response.raise_for_status()
            
            json_data = response.json()
            trades = json_data['data']['data']
            return trades
            
        except requests.exceptions.RequestException as e:
            print(f"Error fetching data: {e}")
            return None
        except KeyError as e:
            print(f"Error parsing response: {e}")
            return None
    
    def calculate_trading_metrics(self, trades: List[Dict]) -> Dict[str, Any]:
        """
        Calculate comprehensive trading metrics
        
        Args:
            trades: List of trade dictionaries
            
        Returns:
            Dictionary containing all trading metrics
        """
        if not trades:
            return {}
            
        df = pd.DataFrame(trades)
        
        # Convert numeric columns
        numeric_cols = ['open_price', 'close_price', 'net_profit', 'profit_gross', 
                       'quantity_closed', 'pips', 'commission', 'swap', 'balance_after']
        for col in numeric_cols:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors='coerce')
        
        # Convert time columns
        if 'close_time' in df.columns:
            df['close_time'] = pd.to_datetime(df['close_time'], errors='coerce')
            df['hour'] = df['close_time'].dt.hour
            df['date'] = df['close_time'].dt.date
        
        # Basic metrics
        total_trades = len(df)
        total_commission = df['commission'].sum() if 'commission' in df.columns else 0.0
        total_swap = df['swap'].sum() if 'swap' in df.columns else 0.0
        total_fees = abs(total_commission) + abs(total_swap)
        
        # Win/Loss analysis
        win_trades = df[df['net_profit'] > 0]
        loss_trades = df[df['net_profit'] < 0]
        
        # Handle NaN values
        win_trades = win_trades.dropna(subset=['net_profit'])
        loss_trades = loss_trades.dropna(subset=['net_profit'])
        
        total_wins = len(win_trades)
        total_losses = len(loss_trades)
        
        wins_sum = win_trades['net_profit'].sum()
        losses_sum = loss_trades['net_profit'].sum()
        
        win_rate_pct = (total_wins / total_trades * 100.0) if total_trades > 0 else 0.0
        net_profit = wins_sum + losses_sum
        avg_profit_per_trade = net_profit / total_trades if total_trades > 0 else 0.0
        
        # Performance metrics
        avg_profit_win = wins_sum / total_wins if total_wins > 0 else 0.0
        avg_loss_per_loss = losses_sum / total_losses if total_losses > 0 else 0.0
        profit_factor = abs(wins_sum / losses_sum) if losses_sum != 0 else float('inf')
        
        # Best/Worst trades
        best_trade = df['net_profit'].max() if 'net_profit' in df.columns else 0.0
        worst_trade = df['net_profit'].min() if 'net_profit' in df.columns else 0.0
        
        # Risk metrics
        max_consecutive_losses = self._calculate_max_consecutive_losses(df['net_profit'])
        max_drawdown_pct = self._calculate_max_drawdown(df)
        
        # Analysis by categories
        time_analysis = self._analyze_by_time(df)
        symbol_analysis = self._analyze_by_symbol(df)
        side_analysis = self._analyze_by_side(df)
        
        # Behavioral metrics
        behavioral = self._analyze_behavior(df)
        
        # Risk KPIs
        risk_kpi = {
            'max_risk_per_trade': abs(worst_trade),
            'limit_daily_stop': abs(worst_trade) * 3,
            'avg_trades_per_day': total_trades / max(len(df['date'].unique()), 1) if 'date' in df.columns else 0
        }
        
        # Additional metrics
        total_pips = df['pips'].sum() if 'pips' in df.columns else 0
        total_volume = df['quantity_closed'].sum() if 'quantity_closed' in df.columns else 0
        
        return {
            'trades': total_trades,
            'net_profit': float(net_profit),
            'win_rate_pct': win_rate_pct,
            'avg_profit_per_trade': avg_profit_per_trade,
            'avg_profit_win': avg_profit_win,
            'avg_loss_per_loss': avg_loss_per_loss,
            'profit_factor': profit_factor,
            'best_trade': float(best_trade),
            'worst_trade': float(worst_trade),
            'max_consecutive_losses': max_consecutive_losses,
            'max_drawdown_pct': max_drawdown_pct,
            'total_commission': float(total_commission),
            'total_swap': float(total_swap),
            'total_fees': total_fees,
            'total_pips': float(total_pips),
            'total_volume': float(total_volume),
            'time_analysis': time_analysis,
            'symbol_analysis': symbol_analysis,
            'side_analysis': side_analysis,
            'behavioral': behavioral,
            'risk_kpi': risk_kpi
        }
    
    def _calculate_max_consecutive_losses(self, profits: pd.Series) -> int:
        """Calculate maximum consecutive losses"""
        max_consecutive = 0
        current_streak = 0
        
        for profit in profits:
            if pd.isna(profit):
                continue
            if profit < 0:
                current_streak += 1
                max_consecutive = max(max_consecutive, current_streak)
            else:
                current_streak = 0
        
        return max_consecutive
    
    def _calculate_max_drawdown(self, df: pd.DataFrame) -> float:
        """Calculate maximum drawdown percentage"""
        if 'balance_after' not in df.columns:
            return 0.0
        
        balance_series = df['balance_after'].dropna()
        if len(balance_series) == 0:
            return 0.0
        
        running_max = balance_series.expanding().max()
        drawdown = (balance_series - running_max) / running_max * 100
        return float(drawdown.min())
    
    def _analyze_by_time(self, df: pd.DataFrame) -> Dict[int, Dict[str, Any]]:
        """Analyze trading performance by hour"""
        time_analysis = {}
        
        if 'hour' not in df.columns:
            return time_analysis
        
        for hour in range(24):
            hour_trades = df[df['hour'] == hour]
            if len(hour_trades) > 0:
                time_analysis[hour] = {
                    'trades': len(hour_trades),
                    'profit': float(hour_trades['net_profit'].sum()),
                    'win_rate': len(hour_trades[hour_trades['net_profit'] > 0]) / len(hour_trades) * 100
                }
        
        return time_analysis
    
    def _analyze_by_symbol(self, df: pd.DataFrame) -> Dict[str, Dict[str, Any]]:
        """Analyze trading performance by symbol"""
        symbol_analysis = {}
        
        if 'symbol' not in df.columns:
            return symbol_analysis
        
        for symbol in df['symbol'].unique():
            symbol_trades = df[df['symbol'] == symbol]
            symbol_analysis[symbol] = {
                'trades': len(symbol_trades),
                'profit': float(symbol_trades['net_profit'].sum()),
                'win_rate': len(symbol_trades[symbol_trades['net_profit'] > 0]) / len(symbol_trades) * 100
            }
        
        return symbol_analysis
    
    def _analyze_by_side(self, df: pd.DataFrame) -> Dict[str, Dict[str, Any]]:
        """Analyze trading performance by side (BUY/SELL)"""
        side_analysis = {}
        
        if 'side' not in df.columns:
            return side_analysis
        
        for side in df['side'].unique():
            side_trades = df[df['side'] == side]
            side_analysis[side] = {
                'trades': len(side_trades),
                'profit': float(side_trades['net_profit'].sum()),
                'win_rate': len(side_trades[side_trades['net_profit'] > 0]) / len(side_trades) * 100
            }
        
        return side_analysis
    
    def _analyze_behavior(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Analyze trading behavior patterns"""
        behavioral = {}
        
        if 'close_time' not in df.columns:
            return behavioral
        
        # Rapid fire detection (trades within 1 hour)
        df_sorted = df.sort_values('close_time')
        rapid_fire_count = 0
        
        for i in range(1, len(df_sorted)):
            time_diff = df_sorted.iloc[i]['close_time'] - df_sorted.iloc[i-1]['close_time']
            if time_diff.total_seconds() < 3600:  # 1 hour
                rapid_fire_count += 1
        
        behavioral['rapid_fire_ratio'] = rapid_fire_count / max(len(df) - 1, 1)
        
        return behavioral
    
    def analyze_trading_account(self, account_number: str) -> Dict[str, Any]:
        """
        Complete analysis of a trading account
        
        Args:
            account_number: Account number to analyze
            
        Returns:
            Complete trading metrics and analysis
        """
        # Fetch data
        trades = self.fetch_trading_data(account_number)
        if not trades:
            return {"error": "Unable to fetch trading data"}
        
        # Calculate metrics
        metrics = self.calculate_trading_metrics(trades)
        
        # Add metadata
        metrics['account_number'] = account_number
        metrics['analysis_date'] = datetime.now().isoformat()
        metrics['total_trades_analyzed'] = len(trades)
        
        return metrics


analyzer = TradingAnalyzer()


@app.get("/")
async def root():
    return {"message": "Trading Analysis API"}


@app.post("/analyze_trading")
async def analyze_trading(request: TradingRequest):
    try:
        result = analyzer.analyze_trading_account(request.account_number)
        
        if "error" in result:
            raise HTTPException(status_code=400, detail=result["error"])
        
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal error: {str(e)}")




if __name__ == "__main__":
    import uvicorn
    host = os.getenv("SERVER_HOST", "0.0.0.0")
    port = int(os.getenv("SERVER_PORT", "8080"))
    uvicorn.run(app, host=host, port=port)


