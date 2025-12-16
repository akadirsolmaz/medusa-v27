# =============================================================================
# MEDUSA V2.7 - HOT DB PROVIDER v2.2.2 (FINAL BUG FIX)
# -----------------------------------------------------------------------------
# Dosya: src/infrastructure/market_data/hot_db_provider.py
# Versiyon: 2.2.2 (Fixed Success Rate Calculation)
# AÃ§Ä±klama: Success rate bug fix, production ready final version
# =============================================================================

import logging
import pandas as pd
import pyodbc
from typing import Optional, Dict, Any, List, Tuple
from datetime import datetime
import time
from contextlib import contextmanager
import warnings
from threading import Lock, RLock
from functools import lru_cache

# Filter pandas warning
warnings.filterwarnings('ignore', message='pandas only supports SQLAlchemy connectable')

# Import settings
try:
    from medusa.config.settings import get_settings
    settings = get_settings()
except ImportError:
    try:
        import sys
        from pathlib import Path
        
        current_file = Path(__file__).resolve()
        project_root = current_file.parents[2]
        if str(project_root.parent) not in sys.path:
            sys.path.insert(0, str(project_root.parent))
        
        from medusa.config.settings import get_settings
        settings = get_settings()
    except Exception as e:
        logging.error(f"âŒ Settings import failed: {e}")
        raise

# Setup logger
logger = logging.getLogger("HotDBProvider")

class HotDBProvider:
    """
    SQL Server (Hot DB) Data Provider - v2.2.2 (FINAL BUG FIX)
    """
    
    def __init__(self, connection_string: Optional[str] = None):
        self.conn_str = connection_string or settings.connection_string_hot
        self.timeout = getattr(settings, 'DB_TIMEOUT', 30)
        
        # Connection Pool
        self._connection_pool: List[pyodbc.Connection] = []
        self._max_pool_size = 5
        self._min_pool_size = 1
        self._pool_lock = RLock()
        self._shutdown_flag = False
        
        # Cache
        self._cache_strategy = "lru"
        self._cache = {}
        self._cache_lock = Lock()
        self._cache_ttl = 5.0
        self._cache_max_size = 1000
        
        # Metrics - FIXED: Separate connection success from query success
        self._metrics = {
            "total_queries": 0,
            "successful_queries": 0,  # Only successful DB queries
            "failed_queries": 0,
            "total_query_time_ns": 0,
            "connection_success": 0,  # Successful connections
            "connection_failures": 0,
            "connection_creations": 0,
            "pool_hits": 0,
            "pool_misses": 0,
            "timeouts": 0,
            "batch_operations": 0,
            "pair_operations": 0,
            "start_time": time.time_ns()
        }
        
        # Cache metrics
        self._cache_metrics = {
            "hits": 0,
            "misses": 0,
            "evictions": 0,
            "size": 0
        }
        
        # Initialize
        self._init_connection_pool()
        
        logger.info("ğŸš€ HotDBProvider v2.2.2 initialized (Bug Fixed)")
        logger.info(f"   Database: {settings.hot_db_name}")
    
    def _init_connection_pool(self):
        """Initialize connection pool"""
        try:
            for _ in range(self._min_pool_size):
                conn = pyodbc.connect(self.conn_str, timeout=self.timeout)
                conn.autocommit = True
                self._connection_pool.append(conn)
                self._metrics["connection_creations"] += 1
        except Exception as e:
            logger.warning(f"Pool initialization failed: {e}")
    
    @contextmanager
    def _get_connection_ctx(self, timeout: Optional[int] = None):
        """
        Connection context manager - FIXED: Don't count as successful query
        """
        conn = None
        query_timeout = timeout or self.timeout
        
        try:
            conn = self._get_connection()
            
            if hasattr(conn, 'timeout'):
                conn.timeout = query_timeout
            
            yield conn
            
            # FIXED: Connection success, not query success
            self._metrics["connection_success"] += 1
            
        except pyodbc.OperationalError as e:
            if 'timeout' in str(e).lower():
                self._metrics["timeouts"] += 1
            raise
        finally:
            if conn:
                self._return_connection(conn)
    
    def _get_connection(self) -> pyodbc.Connection:
        """Get connection with retry logic"""
        if self._shutdown_flag:
            raise RuntimeError("HotDBProvider is shutting down")
        
        max_retries = 2
        for attempt in range(max_retries):
            try:
                # Try pool first
                if self._connection_pool:
                    with self._pool_lock:
                        if self._connection_pool:
                            conn = self._connection_pool.pop()
                            # Quick validation
                            try:
                                cursor = conn.cursor()
                                cursor.execute("SELECT 1")
                                self._metrics["pool_hits"] += 1
                                return conn
                            except:
                                try:
                                    conn.close()
                                except:
                                    pass
                                continue
                
                # Create new connection
                self._metrics["pool_misses"] += 1
                conn = pyodbc.connect(self.conn_str, timeout=self.timeout)
                conn.autocommit = True
                self._metrics["connection_creations"] += 1
                return conn
                
            except pyodbc.OperationalError:
                if attempt < max_retries - 1:
                    time.sleep(0.5)
                    continue
                raise
            except Exception as e:
                logger.error(f"Connection error: {e}")
                raise
        
        raise pyodbc.OperationalError("Failed to get connection")
    
    def _return_connection(self, conn: pyodbc.Connection):
        """Return connection to pool"""
        if not conn or self._shutdown_flag:
            try:
                conn.close()
            except:
                pass
            return

        try:
            # Quick validation
            cursor = conn.cursor()
            cursor.execute("SELECT 1")
            
            with self._pool_lock:
                if len(self._connection_pool) < self._max_pool_size:
                    self._connection_pool.append(conn)
                else:
                    conn.close()
        except:
            try:
                conn.close()
            except:
                pass
    
    # ==================== CORE DATA METHODS ====================
    
    def get_latest_bar(self, symbol: str, timeframe: str = "M1") -> Optional[Dict[str, Any]]:
        """
        Get latest bar - FIXED: Proper success counting
        """
        # Start timing
        start_time = time.perf_counter()
        
        # Increment total queries
        self._metrics["total_queries"] += 1
        
        table_name = f"{symbol}_{timeframe}"
        
        query = """
        SELECT TOP 1 
            BarTime, [Open], High, Low, [Close], Volume
        FROM [{table}] WITH (NOLOCK)
        ORDER BY BarTime DESC
        """.format(table=table_name)
        
        try:
            with self._get_connection_ctx(timeout=5) as conn:
                cursor = conn.cursor()
                cursor.execute(query)
                row = cursor.fetchone()
                
                if row:
                    # Record successful query
                    self._metrics["successful_queries"] += 1
                    
                    # Calculate query time
                    query_time_ns = int((time.perf_counter() - start_time) * 1e9)
                    self._metrics["total_query_time_ns"] += query_time_ns
                    
                    result = {
                        "BarTime": row[0],
                        "Open": self._safe_float(row[1]),
                        "High": self._safe_float(row[2]),
                        "Low": self._safe_float(row[3]),
                        "Close": self._safe_float(row[4]),
                        "Volume": self._safe_int(row[5]),
                        "Symbol": symbol,
                        "Timeframe": timeframe,
                        "Source": "HotDB",
                        "QueryTimeMs": round(query_time_ns / 1e6, 2)
                    }
                    
                    if result["QueryTimeMs"] > 100:
                        logger.warning(f"Slow query ({result['QueryTimeMs']}ms): {table_name}")
                    
                    return result
                
                # No data is still a successful query
                self._metrics["successful_queries"] += 1
                query_time_ns = int((time.perf_counter() - start_time) * 1e9)
                self._metrics["total_query_time_ns"] += query_time_ns
                
                return None
                
        except Exception as e:
            # Failed query
            self._metrics["failed_queries"] += 1
            query_time_ns = int((time.perf_counter() - start_time) * 1e9)
            self._metrics["total_query_time_ns"] += query_time_ns
            
            if "Invalid object name" not in str(e):
                logger.error(f"Error in get_latest_bar ({table_name}): {e}")
            
            return None
    
    def get_latest_bar_cached(self, symbol: str, timeframe: str = "M1") -> Optional[Dict[str, Any]]:
        """
        Cached version with proper metrics
        """
        cache_key = f"{symbol}_{timeframe}"
        now = time.time()
        
        # Check cache
        with self._cache_lock:
            if cache_key in self._cache:
                data, timestamp = self._cache[cache_key]
                if now - timestamp < self._cache_ttl:
                    self._cache_metrics["hits"] += 1
                    return data
        
        # Cache miss
        self._cache_metrics["misses"] += 1
        data = self.get_latest_bar(symbol, timeframe)
        
        # Update cache
        if data:
            with self._cache_lock:
                self._cache[cache_key] = (data, now)
                self._cache_metrics["size"] = len(self._cache)
                
                # Evict if needed
                if len(self._cache) > self._cache_max_size:
                    self._evict_oldest_cache_items()
        
        return data
    
    def _evict_oldest_cache_items(self, count: int = 10):
        """Evict oldest cache items"""
        with self._cache_lock:
            if not self._cache:
                return
            
            sorted_items = sorted(self._cache.items(), key=lambda x: x[1][1])
            for i in range(min(count, len(sorted_items))):
                key, _ = sorted_items[i]
                del self._cache[key]
                self._cache_metrics["evictions"] += 1
            
            self._cache_metrics["size"] = len(self._cache)
    
    # ==================== METRICS - FIXED ====================
    
    def get_metrics(self) -> Dict[str, Any]:
        """
        Get metrics - FIXED SUCCESS RATE CALCULATION
        """
        total_queries = self._metrics["total_queries"]
        successful_queries = self._metrics["successful_queries"]
        failed_queries = self._metrics["failed_queries"]
        
        # FIXED: Calculate success rate properly
        success_rate = 0.0
        if total_queries > 0:
            success_rate = (successful_queries / total_queries) * 100
        
        # Calculate average query time
        avg_query_time_ms = 0.0
        if total_queries > 0:
            avg_query_time_ms = (self._metrics["total_query_time_ns"] / total_queries) / 1e6
        
        # Calculate uptime
        uptime_seconds = (time.time_ns() - self._metrics["start_time"]) / 1e9
        
        # Calculate cache hit ratio
        cache_hits = self._cache_metrics["hits"]
        cache_misses = self._cache_metrics["misses"]
        cache_hit_ratio = 0.0
        if (cache_hits + cache_misses) > 0:
            cache_hit_ratio = (cache_hits / (cache_hits + cache_misses)) * 100
        
        # Calculate pool hit ratio
        pool_hits = self._metrics["pool_hits"]
        pool_misses = self._metrics["pool_misses"]
        pool_hit_ratio = 0.0
        if (pool_hits + pool_misses) > 0:
            pool_hit_ratio = (pool_hits / (pool_hits + pool_misses)) * 100
        
        return {
            # Database info
            "database": settings.hot_db_name,
            "uptime_seconds": round(uptime_seconds, 2),
            
            # Query metrics - FIXED
            "total_queries": total_queries,
            "successful_queries": successful_queries,
            "failed_queries": failed_queries,
            "success_rate": round(success_rate, 1),  # Now always â‰¤ 100%
            "avg_query_time_ms": round(avg_query_time_ms, 2),
            "timeouts": self._metrics["timeouts"],
            
            # Connection metrics
            "connection_pool_size": len(self._connection_pool),
            "connection_creations": self._metrics["connection_creations"],
            "connection_success": self._metrics["connection_success"],
            "connection_failures": self._metrics["connection_failures"],
            "pool_hits": pool_hits,
            "pool_misses": pool_misses,
            "pool_hit_ratio": round(pool_hit_ratio, 1),
            
            # Cache metrics
            "cache_hits": cache_hits,
            "cache_misses": cache_misses,
            "cache_hit_ratio": round(cache_hit_ratio, 1),
            "cache_size": self._cache_metrics["size"],
            "cache_max_size": self._cache_max_size,
            "cache_evictions": self._cache_metrics["evictions"],
            
            # Operation metrics
            "batch_operations": self._metrics["batch_operations"],
            "pair_operations": self._metrics["pair_operations"],
            
            # Status
            "status": "ACTIVE",
            "timestamp": datetime.now().isoformat()
        }
    
    # ==================== OTHER METHODS (Unchanged) ====================
    
    def get_multiple_latest_bars(self, symbols: List[str], timeframe: str = "M1") -> Dict[str, Optional[Dict]]:
        """Get latest bars for multiple symbols"""
        self._metrics["batch_operations"] += 1
        results = {}
        for symbol in symbols:
            results[symbol] = self.get_latest_bar_cached(symbol, timeframe)
        return results
    
    def get_history(self, symbol: str, timeframe: str = "M1", 
                   limit: int = 100, columns: List[str] = None) -> pd.DataFrame:
        """Get historical data"""
        self._metrics["total_queries"] += 1
        table_name = f"{symbol}_{timeframe}"
        
        if columns is None:
            columns = ["BarTime", "Close"]
        
        cols_str = ", ".join([f"[{col}]" for col in columns])
        query = f"""
        SELECT TOP {limit} {cols_str}
        FROM [{table_name}] WITH (NOLOCK)
        ORDER BY BarTime DESC
        """
        
        try:
            with self._get_connection_ctx(timeout=10) as conn:
                df = pd.read_sql(query, conn)
                
                if not df.empty and 'BarTime' in df.columns:
                    df.set_index('BarTime', inplace=True)
                    df.sort_index(ascending=True, inplace=True)
                
                self._metrics["successful_queries"] += 1
                return df
                
        except Exception as e:
            self._metrics["failed_queries"] += 1
            if "Invalid object name" not in str(e):
                logger.error(f"History error ({table_name}): {e}")
            return pd.DataFrame()
    
    def get_pair_data(self, symbol1: str, symbol2: str, timeframe: str = "M1",
                     limit: int = 100) -> Dict[str, pd.DataFrame]:
        """Get synchronized pair data"""
        self._metrics["pair_operations"] += 1
        df1 = self.get_history(symbol1, timeframe, limit, ["BarTime", "Close"])
        df2 = self.get_history(symbol2, timeframe, limit, ["BarTime", "Close"])
        
        result = {symbol1: df1, symbol2: df2}
        
        if not df1.empty and not df2.empty:
            aligned = pd.concat(
                [df1.rename(columns={'Close': symbol1}), 
                 df2.rename(columns={'Close': symbol2})],
                axis=1, join='inner'
            )
            result['aligned'] = aligned
        
        return result
    
    def check_table_exists(self, symbol: str, timeframe: str = "M1") -> bool:
        """Check if table exists"""
        table_name = f"{symbol}_{timeframe}"
        query = "SELECT COUNT(*) FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_NAME = ?"
        try:
            with self._get_connection_ctx() as conn:
                cursor = conn.cursor()
                cursor.execute(query, table_name)
                return cursor.fetchone()[0] > 0
        except:
            return False
    
    def get_table_row_count(self, symbol: str, timeframe: str = "M1") -> int:
        """Get row count for a table"""
        try:
            with self._get_connection_ctx() as conn:
                cursor = conn.cursor()
                cursor.execute(f"SELECT COUNT(*) FROM [{symbol}_{timeframe}] WITH (NOLOCK)")
                return cursor.fetchone()[0]
        except:
            return 0
    
    def _safe_float(self, value) -> float:
        try:
            return float(value) if value is not None else 0.0
        except:
            return 0.0
    
    def _safe_int(self, value) -> int:
        try:
            return int(value) if value is not None else 0
        except:
            return 0
    
    def health_check(self) -> Tuple[bool, Dict[str, Any]]:
        """Health check"""
        info = {"database_connected": False, "errors": []}
        try:
            with self._get_connection_ctx(timeout=5) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT DB_NAME()")
                info["database_connected"] = True
                info["database_name"] = cursor.fetchone()[0]
            
            # Check a sample table
            if settings.allowed_roots:
                sample_symbol = f"F_{list(settings.allowed_roots)[0]}"
                info["sample_table_exists"] = self.check_table_exists(sample_symbol, "M1")
            
            return True, info
        except Exception as e:
            info["errors"].append(str(e))
            return False, info
    
    def shutdown(self):
        """Shutdown"""
        logger.info("Shutting down HotDBProvider...")
        self._shutdown_flag = True
        with self._pool_lock:
            for conn in self._connection_pool:
                try:
                    conn.close()
                except:
                    pass
            self._connection_pool.clear()
        logger.info("HotDBProvider shutdown complete")

# ==================== SINGLETON ====================

_hot_db_instance = None
_instance_lock = Lock()

def get_hot_db_provider(connection_string: Optional[str] = None) -> HotDBProvider:
    global _hot_db_instance
    if _hot_db_instance is None:
        with _instance_lock:
            if _hot_db_instance is None:
                _hot_db_instance = HotDBProvider(connection_string)
    return _hot_db_instance

# ==================== FINAL TEST ====================

if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%H:%M:%S'
    )
    
    print("\n" + "="*60)
    print("ğŸ§ª HOT DB PROVIDER v2.2.2 - FINAL BUG FIX TEST")
    print("="*60)
    
    try:
        provider = get_hot_db_provider()
        
        # Health check
        healthy, health_info = provider.health_check()
        print(f"Health: {'âœ… OK' if healthy else 'âŒ FAIL'}")
        
        if healthy and settings.allowed_roots:
            # Test a symbol
            test_symbol = f"F_{list(settings.allowed_roots)[0]}"
            print(f"\nTesting Symbol: {test_symbol}")
            
            # Get data
            bar = provider.get_latest_bar(test_symbol)
            if bar:
                print(f"âœ… Data Retrieved: {bar['Close']:.2f}")
            
            # Get cached data
            cached_bar = provider.get_latest_bar_cached(test_symbol)
            if cached_bar:
                print(f"âœ… Cached Data: {cached_bar['Close']:.2f}")
            
            # Get metrics
            print(f"\nğŸ“Š Metrics (After Test):")
            metrics = provider.get_metrics()
            
            # Critical metrics to verify
            critical_metrics = [
                ("total_queries", "Total Queries"),
                ("successful_queries", "Successful Queries"),
                ("failed_queries", "Failed Queries"),
                ("success_rate", "Success Rate"),
                ("cache_hit_ratio", "Cache Hit Ratio"),
            ]
            
            for key, label in critical_metrics:
                if key in metrics:
                    value = metrics[key]
                    # Check success rate is â‰¤ 100%
                    if key == "success_rate":
                        if 0 <= value <= 100:
                            print(f"   {label:20}: {value}% âœ…")
                        else:
                            print(f"   {label:20}: {value}% âŒ (BUG!)")
                    else:
                        print(f"   {label:20}: {value}")
            
            # Verify success rate logic
            total = metrics.get("total_queries", 0)
            successful = metrics.get("successful_queries", 0)
            rate = metrics.get("success_rate", 0)
            
            print(f"\nâœ… Verification:")
            print(f"   Total Queries: {total}")
            print(f"   Successful: {successful}")
            print(f"   Failed: {metrics.get('failed_queries', 0)}")
            print(f"   Calculated Rate: {rate}%")
            
            if 0 <= rate <= 100:
                print(f"   âœ… SUCCESS RATE VALID")
            else:
                print(f"   âŒ SUCCESS RATE INVALID")
        
        print(f"\nâœ… FINAL TEST COMPLETE")
        
    except Exception as e:
        print(f"âŒ TEST FAILED: {e}")
        import traceback
        traceback.print_exc()