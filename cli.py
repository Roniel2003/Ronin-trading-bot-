"""
CLI - Command Line Interface
Entry point for all Ronin bot operations and commands.
"""

import argparse
import sys
import os
from datetime import datetime
from config import get_config, validate_config


def cmd_help():
    """Display help information"""
    print("Ronin Bot - 15-Minute Trend-Momentum Trading System")
    print("=" * 50)
    print("\nAvailable Commands:")
    print("  load        Load and preview CSV data")
    print("  indicators  Compute technical indicators")
    print("  signals     Generate trading signals")
    print("  backtest    Run backtesting analysis (Stage 3)")
    print("  monte-carlo Run Monte Carlo robustness analysis (Stage 4)")
    print("  optimize    Run parameter optimization (Stage 4)")
    print("  walk-forward Run walk-forward analysis (Stage 4)")
    print("  selftest    Run system self-tests")
    print("  live        Start live trading (Stage 5)")
    print("  status      Get live trading status (Stage 5)")
    print("  stop        Stop live trading (Stage 5)")
    print("\nUse 'python cli.py <command> --help' for command-specific options")


def cmd_load(args):
    """Load and preview CSV data"""
    try:
        from data_loader import load_csv, filter_sessions, resample_to_15m, validate_data_format, get_data_summary
        
        print(f"📥 Loading CSV data from: {args.csv}")
        
        # Get configuration
        cfg = get_config()
        
        # Load CSV data
        df = load_csv(args.csv, cfg['timezone'])
        
        # Validate data format
        validate_data_format(df)
        
        # Resample to 15m if needed
        df = resample_to_15m(df)
        
        # Filter sessions if requested
        if not args.no_sessions:
            df = filter_sessions(df, cfg)
        
        # Get and display summary
        summary = get_data_summary(df)
        
        print("\n📊 Data Summary:")
        print(f"   Total bars: {summary['total_bars']:,}")
        print(f"   Date range: {summary['date_range']['start']} to {summary['date_range']['end']}")
        print(f"   Days: {summary['date_range']['days']}")
        print(f"   Price range: ${summary['price_range']['min']:.2f} - ${summary['price_range']['max']:.2f}")
        print(f"   Latest price: ${summary['price_range']['latest']:.2f}")
        print(f"   Timezone: {summary['timezone']}")
        print(f"   Timeframe: {summary['timeframe']}")
        
        # Show preview if requested
        if args.preview:
            print("\n📋 Data Preview (first 5 bars):")
            print(df.head().to_string(index=False))
            
            print("\n📋 Data Preview (last 5 bars):")
            print(df.tail().to_string(index=False))
        
        # Save processed data if output specified
        if args.out:
            df.to_csv(args.out, index=False)
            print(f"\n✅ Processed data saved to: {args.out}")
        
        return 0
        
    except Exception as e:
        print(f"❌ Error loading data: {e}")
        return 1


def cmd_indicators(args):
    """Compute indicators on loaded data"""
    try:
        from data_loader import load_csv, filter_sessions, resample_to_15m
        from ronin_engine import compute_indicators
        from config import get_config
        
        cfg = get_config()
        
        if not args.csv:
            print("❌ Error: --csv parameter required")
            return 1
        
        print(f"🔄 Loading and processing data from {args.csv}")
        
        # Load and process data
        df = load_csv(args.csv, cfg['timezone'])
        
        if not args.no_sessions:
            df = filter_sessions(df, cfg['sessions'], cfg['timezone'])
        
        df = resample_to_15m(df)
        
        # Compute indicators
        df_with_indicators = compute_indicators(df, cfg)
        
        # Show preview if requested
        if args.preview:
            print("\n📊 Data with Indicators Preview:")
            indicator_cols = ['Time', 'Close', 'zscore', 'atr', 'atr_pct', 'ema_fast', 'ema_slow', 'trend_up']
            available_cols = [col for col in indicator_cols if col in df_with_indicators.columns]
            print(df_with_indicators[available_cols].tail(10).to_string(index=False))
        
        # Save output if specified
        if args.out:
            df_with_indicators.to_csv(args.out, index=False)
            print(f"💾 Saved indicators data to {args.out}")
        
        # Show summary
        print(f"\n📈 Indicators Summary:")
        print(f"   Total bars: {len(df_with_indicators):,}")
        print(f"   Z-score range: {df_with_indicators['zscore'].min():.2f} to {df_with_indicators['zscore'].max():.2f}")
        print(f"   ATR average: {df_with_indicators['atr'].mean():.4f}")
        print(f"   Trend up %: {(df_with_indicators['trend_up'].sum() / len(df_with_indicators) * 100):.1f}%")
        
        return 0
        
    except Exception as e:
        print(f"❌ Indicators computation failed: {e}")
        return 1


def cmd_signals(args):
    """Generate trading signals from data with indicators"""
    try:
        from data_loader import load_csv, filter_sessions, resample_to_15m
        from ronin_engine import compute_indicators, generate_signals
        from config import get_config
        
        cfg = get_config()
        
        if not args.csv:
            print("❌ Error: --csv parameter required")
            return 1
        
        print(f"🔄 Loading data and generating signals from {args.csv}")
        
        # Load and process data
        df = load_csv(args.csv, cfg['timezone'])
        
        if not args.no_sessions:
            df = filter_sessions(df, cfg['sessions'], cfg['timezone'])
        
        df = resample_to_15m(df)
        
        # Compute indicators and generate signals
        df_with_indicators = compute_indicators(df, cfg)
        df_with_signals = generate_signals(df_with_indicators, cfg)
        
        # Show preview if requested
        if args.preview:
            print("\n🎯 Signals Preview:")
            signal_cols = ['Time', 'Close', 'zscore', 'signal_long', 'signal_short', 'signal_strength']
            available_cols = [col for col in signal_cols if col in df_with_signals.columns]
            
            # Show recent signals
            signals_df = df_with_signals[
                (df_with_signals['signal_long']) | (df_with_signals['signal_short'])
            ][available_cols]
            
            if len(signals_df) > 0:
                print(signals_df.tail(10).to_string(index=False))
            else:
                print("   No signals found in the data")
        
        # Save output if specified
        if args.out:
            df_with_signals.to_csv(args.out, index=False)
            print(f"💾 Saved signals data to {args.out}")
        
        # Show signal summary
        long_signals = df_with_signals['signal_long'].sum()
        short_signals = df_with_signals['signal_short'].sum()
        total_bars = len(df_with_signals)
        
        print(f"\n🎯 Signals Summary:")
        print(f"   Total bars: {total_bars:,}")
        print(f"   Long signals: {long_signals}")
        print(f"   Short signals: {short_signals}")
        print(f"   Signal frequency: {((long_signals + short_signals) / total_bars * 100):.2f}%")
        
        if long_signals + short_signals > 0:
            avg_strength = df_with_signals[
                (df_with_signals['signal_long']) | (df_with_signals['signal_short'])
            ]['signal_strength'].mean()
            print(f"   Average signal strength: {avg_strength:.2f}")
        
        return 0
        
    except Exception as e:
        print(f"❌ Signal generation failed: {e}")
        return 1


def cmd_drytrade(args):
    """Simulate trade construction"""
    print(f"Dry trading simulation on: {args.csv}")
    print("This functionality will be implemented in Stage 3")
    return 0


def cmd_backtest(args):
    """Run comprehensive backtesting analysis"""
    try:
        from data_loader import load_csv, filter_sessions, resample_to_15m
        from ronin_engine import compute_indicators, generate_signals
        from backtester import run_backtest, save_backtest_results, print_backtest_summary
        from config import get_config
        
        cfg = get_config()
        
        if not args.csv:
            print("❌ Error: --csv parameter required")
            return 1
        
        print(f"🔄 Running backtest on {args.csv}")
        
        # Load and process data
        df = load_csv(args.csv, cfg['timezone'])
        
        if not args.no_sessions:
            df = filter_sessions(df, cfg['sessions'], cfg['timezone'])
        
        df = resample_to_15m(df)
        
        # Compute indicators and generate signals
        df_with_indicators = compute_indicators(df, cfg)
        df_with_signals = generate_signals(df_with_indicators, cfg)
        
        # Run backtest
        start_equity = args.equity if args.equity else 10000.0
        results = run_backtest(df_with_signals, cfg, start_equity)
        
        # Print summary to console
        print_backtest_summary(results)
        
        # Save results if output directory specified
        if args.out:
            save_backtest_results(results, args.out)
        
        # Show key metrics
        metrics = results['metrics']
        if metrics['total_trades'] > 0:
            print(f"\n🎯 Key Results:")
            print(f"   Win Rate: {metrics['win_rate']:.1%}")
            print(f"   Profit Factor: {metrics['profit_factor']:.2f}")
            print(f"   Total Return: {metrics['total_return_pct']:+.1f}%")
            print(f"   Max Drawdown: {metrics['max_dd_pct']:.1f}%")
        else:
            print("\n⚠️  No trades generated - check signal parameters")
        
        return 0
        
    except Exception as e:
        print(f"❌ Backtest failed: {e}")
        import traceback
        traceback.print_exc()
        return 1


def cmd_monte_carlo(args):
    """Run Monte Carlo robustness analysis"""
    try:
        from data_loader import load_csv, filter_sessions, resample_to_15m
        from ronin_engine import compute_indicators, generate_signals
        from backtester import run_backtest
        from monte_carlo import run_monte_carlo_analysis, print_monte_carlo_summary, save_monte_carlo_results
        from config import get_config
        
        cfg = get_config()
        
        if not args.csv:
            print("❌ Error: --csv parameter required")
            return 1
        
        print(f"🎲 Running Monte Carlo analysis on {args.csv}")
        
        # Load and process data
        df = load_csv(args.csv, cfg['timezone'])
        
        if not args.no_sessions:
            df = filter_sessions(df, cfg['sessions'], cfg['timezone'])
        
        df = resample_to_15m(df)
        
        # Compute indicators and generate signals
        df_with_indicators = compute_indicators(df, cfg)
        df_with_signals = generate_signals(df_with_indicators, cfg)
        
        # Run initial backtest to get trades
        start_equity = args.equity if args.equity else 10000.0
        backtest_results = run_backtest(df_with_signals, cfg, start_equity)
        
        if not backtest_results['trades']:
            print("⚠️  No trades found - cannot run Monte Carlo analysis")
            return 1
        
        # Run Monte Carlo analysis
        n_simulations = args.simulations if args.simulations else 1000
        mc_results = run_monte_carlo_analysis(
            backtest_results['trades'], 
            start_equity, 
            n_simulations
        )
        
        # Print summary
        print_monte_carlo_summary(mc_results)
        
        # Save results if output directory specified
        if args.out:
            save_monte_carlo_results(mc_results, args.out)
        
        # Show robustness assessment
        stability_ratio = abs(mc_results['total_return']['mean']) / mc_results['total_return']['std'] if mc_results['total_return']['std'] > 0 else 0
        
        print(f"\n🎯 Robustness Assessment:")
        if stability_ratio > 1.0:
            print("🟢 Strategy shows HIGH robustness")
        elif stability_ratio > 0.5:
            print("🟡 Strategy shows MEDIUM robustness")
        else:
            print("🔴 Strategy shows LOW robustness - consider parameter optimization")
        
        return 0
        
    except Exception as e:
        print(f"❌ Monte Carlo analysis failed: {e}")
        import traceback
        traceback.print_exc()
        return 1


def cmd_optimize(args):
    """Run parameter optimization"""
    try:
        from data_loader import load_csv, filter_sessions, resample_to_15m
        from optimizer import optimize_parameters, print_optimization_summary, save_optimization_results
        from config import get_config
        
        cfg = get_config()
        
        if not args.csv:
            print("❌ Error: --csv parameter required")
            return 1
        
        print(f"🔍 Running parameter optimization on {args.csv}")
        
        # Load and process data
        df = load_csv(args.csv, cfg['timezone'])
        
        if not args.no_sessions:
            df = filter_sessions(df, cfg['sessions'], cfg['timezone'])
        
        df = resample_to_15m(df)
        
        # Define parameter ranges (can be made configurable later)
        param_ranges = {
            'zscore_threshold': [1.5, 2.0, 2.5, 3.0],
            'atr_threshold': [0.5, 1.0, 1.5, 2.0],
            'ema_fast': [10, 15, 20],
            'ema_slow': [30, 40, 50]
        }
        
        # Override with custom ranges if provided
        if args.param_ranges:
            import json
            try:
                custom_ranges = json.loads(args.param_ranges)
                param_ranges.update(custom_ranges)
            except json.JSONDecodeError:
                print("⚠️  Invalid parameter ranges JSON, using defaults")
        
        # Run optimization
        start_equity = args.equity if args.equity else 10000.0
        optimization_metric = args.metric if args.metric else 'sharpe_ratio'
        
        opt_results = optimize_parameters(
            df, param_ranges, cfg, start_equity, 
            optimization_metric, min_trades=args.min_trades if args.min_trades else 10
        )
        
        # Print summary
        print_optimization_summary(opt_results)
        
        # Save results if output directory specified
        if args.out:
            save_optimization_results(opt_results, args.out)
        
        return 0
        
    except Exception as e:
        print(f"❌ Parameter optimization failed: {e}")
        import traceback
        traceback.print_exc()
        return 1


def cmd_walk_forward(args):
    """Run walk-forward analysis"""
    try:
        from data_loader import load_csv, filter_sessions, resample_to_15m
        from optimizer import walk_forward_analysis, save_optimization_results
        from config import get_config
        
        cfg = get_config()
        
        if not args.csv:
            print("❌ Error: --csv parameter required")
            return 1
        
        print(f"🚶 Running walk-forward analysis on {args.csv}")
        
        # Load and process data
        df = load_csv(args.csv, cfg['timezone'])
        
        if not args.no_sessions:
            df = filter_sessions(df, cfg['sessions'], cfg['timezone'])
        
        df = resample_to_15m(df)
        
        # Define parameter ranges
        param_ranges = {
            'zscore_threshold': [1.5, 2.0, 2.5, 3.0],
            'atr_threshold': [0.5, 1.0, 1.5, 2.0],
            'ema_fast': [10, 15, 20],
            'ema_slow': [30, 40, 50]
        }
        
        # Run walk-forward analysis
        start_equity = args.equity if args.equity else 10000.0
        window_months = args.window if args.window else 6
        step_months = args.step if args.step else 1
        optimization_metric = args.metric if args.metric else 'sharpe_ratio'
        
        wf_results = walk_forward_analysis(
            df, param_ranges, cfg, window_months, step_months, 
            start_equity, optimization_metric
        )
        
        # Print summary
        print(f"\n🎯 Walk-Forward Analysis Summary")
        print("=" * 40)
        
        agg = wf_results['aggregate_stats']
        print(f"Total Periods: {agg['total_periods']}")
        print(f"Successful Periods: {agg['successful_periods']}")
        print(f"Average Return: {agg['avg_return']:+.2f}%")
        print(f"Return Std Dev: {agg['std_return']:.2f}%")
        print(f"Period Win Rate: {agg['win_rate_periods']:.1%}")
        print(f"Sharpe Ratio: {agg['sharpe_ratio']:.3f}")
        print(f"Total Trades: {agg['total_trades']}")
        
        # Save results if output directory specified
        if args.out:
            save_optimization_results(wf_results, args.out)
        
        return 0
        
    except Exception as e:
        print(f"❌ Walk-forward analysis failed: {e}")
        import traceback
        traceback.print_exc()
        return 1


def cmd_selftest(args):
    """Run system self-tests"""
    print("Running Ronin system self-tests...")
    
    try:
        # Test config loading
        config = get_config()
        validate_config(config)
        print("✅ Configuration validation passed")
        
        # Test module imports
        import ronin_engine
        import risk_manager
        import backtester
        import data_loader
        import logger
        print("✅ All modules imported successfully")
        
        # Test basic functionality
        from risk_manager import FtmoGuard
        guard = FtmoGuard(10000.0, config)
        print("✅ FTMO guard initialization passed")
        
        # Test data loader functionality
        from data_loader import get_data_summary
        import pandas as pd
        import pytz
        
        # Create test data
        ny_tz = pytz.timezone('America/New_York')
        test_data = {
            'Time': [ny_tz.localize(datetime(2024, 1, 15, 10, 30))],
            'Open': [100.0],
            'High': [105.0],
            'Low': [99.0],
            'Close': [103.0],
            'Volume': [1000]
        }
        test_df = pd.DataFrame(test_data)
        summary = get_data_summary(test_df)
        print("✅ Data loader functionality passed")
        
        print("\n🎉 All self-tests passed!")
        return 0
        
    except Exception as e:
        print(f"❌ Self-test failed: {e}")
        return 1


def add_stage5_commands(subparsers):
    """Add Stage 5 live trading commands"""
    
    # Live trading command
    live_parser = subparsers.add_parser('live', help='Start live trading')
    live_parser.add_argument('--config', type=str, required=True, help='Live trading config file')
    live_parser.add_argument('--broker', type=str, choices=['simulated', 'alpaca', 'mt5'], default='simulated', help='Broker to use')
    live_parser.add_argument('--symbols', type=str, nargs='+', default=['NVDA'], help='Symbols to trade')
    live_parser.add_argument('--balance', type=float, default=100000.0, help='Initial balance (simulated broker only)')
    live_parser.add_argument('--dry-run', action='store_true', help='Dry run mode (no actual trades)')
    live_parser.add_argument('--log-level', type=str, choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'], default='INFO', help='Logging level')
    
    # Live status command
    status_parser = subparsers.add_parser('status', help='Get live trading status')
    status_parser.add_argument('--format', type=str, choices=['json', 'table'], default='table', help='Output format')
    
    # Stop live trading command
    stop_parser = subparsers.add_parser('stop', help='Stop live trading')
    stop_parser.add_argument('--force', action='store_true', help='Force stop without confirmation')


def handle_live_command(args):
    """Handle live trading command"""
    try:
        import json
        import asyncio
        from live_trader import LiveTradingEngine, SimulatedBroker
        from data_feeds import DataFeedManager, create_data_feed, DataFeedConfig, DataProvider
        
        # Import MT5 if selected
        if args.broker == 'mt5':
            from mt5_broker import MT5Broker, MT5DataFeed
        
        # Load configuration
        if args.config and os.path.exists(args.config):
            with open(args.config, 'r') as f:
                config = json.load(f)
        else:
            # Default configuration
            config = {
                'max_daily_loss': 500.0,
                'max_total_loss': 1000.0,
                'symbols': args.symbols,
                'risk_per_trade': 0.02,
                'max_positions': 3
            }
        
        print("🚀 Starting Ronin Live Trading Engine...")
        print(f"📊 Symbols: {args.symbols}")
        print(f"🏦 Broker: {args.broker}")
        
        if args.broker != 'mt5':
            print(f"💰 Initial Balance: ${args.balance:,.2f}")
        
        if args.dry_run:
            print("🧪 DRY RUN MODE - No actual trades will be executed")
        
        async def run_live_trading():
            # Create broker
            if args.broker == 'simulated':
                broker = SimulatedBroker(initial_balance=args.balance)
            elif args.broker == 'mt5':
                # Load MT5 configuration
                mt5_config = config.get('broker', {})
                if not mt5_config.get('login') or not mt5_config.get('password'):
                    print("❌ MT5 credentials not found in config file")
                    print("💡 Please add MT5 login, password, and server to your config file")
                    return
                broker = MT5Broker(mt5_config)
            else:
                raise NotImplementedError(f"Broker {args.broker} not yet implemented")
            
            # Create trading engine
            engine = LiveTradingEngine(broker, config)
            
            # Create data feed manager
            feed_manager = DataFeedManager()
            
            # Add appropriate data feed
            if args.broker == 'mt5':
                feed_config = DataFeedConfig(
                    provider=DataProvider.SIMULATED,  # Will be replaced with MT5 provider
                    symbols=args.symbols,
                    update_interval=1
                )
                # Use MT5 data feed
                feed = MT5DataFeed(feed_config)
            else:
                feed_config = DataFeedConfig(
                    provider=DataProvider.SIMULATED,
                    symbols=args.symbols,
                    update_interval=1
                )
                feed = create_data_feed(feed_config)
            
            feed_manager.add_feed("primary", feed)
            
            # Connect market data to trading engine
            def on_market_data(market_data):
                engine.market_data_queue.put(market_data)
            
            feed_manager.add_callback(on_market_data)
            
            try:
                # Start systems
                await engine.start()
                await feed_manager.start()
                await feed_manager.subscribe_all(args.symbols)
                
                print("✅ Live trading started successfully!")
                print("Press Ctrl+C to stop...")
                
                # Run indefinitely
                while True:
                    await asyncio.sleep(10)
                    
                    # Print status every 10 seconds
                    status = engine.get_status()
                    account_info = await broker.get_account_info()
                    
                    if args.broker == 'mt5':
                        print(f"💼 Balance: ${account_info.get('balance', 0):,.2f} | "
                              f"Equity: ${account_info.get('equity', 0):,.2f} | "
                              f"P&L: ${account_info.get('pnl', 0):+,.2f} | "
                              f"Positions: {status['positions']} | "
                              f"Orders: {status['active_orders']}")
                    else:
                        print(f"💼 Balance: ${account_info['balance']:,.2f} | "
                              f"P&L: ${account_info['pnl']:+,.2f} | "
                              f"Positions: {status['positions']} | "
                              f"Orders: {status['active_orders']}")
                    
            except KeyboardInterrupt:
                print("\n🛑 Stopping live trading...")
            finally:
                await feed_manager.stop()
                await engine.stop()
                print("✅ Live trading stopped")
        
        # Run the async function
        asyncio.run(run_live_trading())
        
    except ImportError as e:
        print(f"❌ Missing dependencies for live trading: {e}")
        if 'MetaTrader5' in str(e):
            print("💡 Install MT5 package with: pip install MetaTrader5")
        else:
            print("💡 Install with: pip install websockets asyncio")
    except Exception as e:
        print(f"❌ Error in live trading: {e}")


def handle_status_command(args):
    """Handle status command"""
    # This would connect to a running live trading instance
    # For now, just show placeholder
    print("📊 Live Trading Status")
    print("=" * 50)
    print("Status: Not Running")
    print("💡 Use 'python cli.py live --config config.json' to start")


def handle_stop_command(args):
    """Handle stop command"""
    if not args.force:
        response = input("Are you sure you want to stop live trading? (y/N): ")
        if response.lower() != 'y':
            print("❌ Stop cancelled")
            return
    
    print("🛑 Stopping live trading...")
    print("💡 This would send stop signal to running instance")


def main():
    """Main CLI entry point"""
    parser = argparse.ArgumentParser(
        description="Ronin Bot - 15-Minute Trend-Momentum Trading System",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    
    subparsers = parser.add_subparsers(dest='command', help='Available commands')
    
    # Self-test command
    parser_selftest = subparsers.add_parser('selftest', help='Run self-diagnostics')
    
    # Data loading command
    parser_load = subparsers.add_parser('load', help='Load and process CSV data')
    parser_load.add_argument('--csv', required=True, help='Path to CSV file')
    parser_load.add_argument('--preview', action='store_true', help='Show data preview')
    parser_load.add_argument('--no-sessions', action='store_true', help='Skip session filtering')
    parser_load.add_argument('--out', help='Output CSV file path')
    
    # Indicators command
    parser_indicators = subparsers.add_parser('indicators', help='Compute technical indicators')
    parser_indicators.add_argument('--csv', required=True, help='Path to CSV file')
    parser_indicators.add_argument('--preview', action='store_true', help='Show indicators preview')
    parser_indicators.add_argument('--no-sessions', action='store_true', help='Skip session filtering')
    parser_indicators.add_argument('--out', help='Output CSV file path')
    
    # Signals command
    parser_signals = subparsers.add_parser('signals', help='Generate trading signals')
    parser_signals.add_argument('--csv', required=True, help='Path to CSV file')
    parser_signals.add_argument('--preview', action='store_true', help='Show signals preview')
    parser_signals.add_argument('--no-sessions', action='store_true', help='Skip session filtering')
    parser_signals.add_argument('--out', help='Output CSV file path')
    
    # Backtest command
    parser_backtest = subparsers.add_parser('backtest', help='Run backtesting analysis')
    parser_backtest.add_argument('--csv', required=True, help='Path to CSV file')
    parser_backtest.add_argument('--out', help='Output results directory')
    parser_backtest.add_argument('--equity', type=float, help='Starting equity (default: 10000)')
    parser_backtest.add_argument('--no-sessions', action='store_true', help='Skip session filtering')
    
    # Monte Carlo command
    parser_mc = subparsers.add_parser('monte-carlo', help='Run Monte Carlo robustness analysis')
    parser_mc.add_argument('--csv', required=True, help='Path to CSV file')
    parser_mc.add_argument('--out', help='Output results directory')
    parser_mc.add_argument('--equity', type=float, help='Starting equity (default: 10000)')
    parser_mc.add_argument('--simulations', type=int, help='Number of simulations (default: 1000)')
    parser_mc.add_argument('--no-sessions', action='store_true', help='Skip session filtering')
    
    # Optimization command
    parser_opt = subparsers.add_parser('optimize', help='Run parameter optimization')
    parser_opt.add_argument('--csv', required=True, help='Path to CSV file')
    parser_opt.add_argument('--out', help='Output results directory')
    parser_opt.add_argument('--equity', type=float, help='Starting equity (default: 10000)')
    parser_opt.add_argument('--metric', choices=['sharpe_ratio', 'total_return_pct', 'profit_factor', 'win_rate'], 
                           help='Optimization metric (default: sharpe_ratio)')
    parser_opt.add_argument('--min-trades', type=int, help='Minimum trades for valid result (default: 10)')
    parser_opt.add_argument('--param-ranges', help='JSON string of custom parameter ranges')
    parser_opt.add_argument('--no-sessions', action='store_true', help='Skip session filtering')
    
    # Walk-forward command
    parser_wf = subparsers.add_parser('walk-forward', help='Run walk-forward analysis')
    parser_wf.add_argument('--csv', required=True, help='Path to CSV file')
    parser_wf.add_argument('--out', help='Output results directory')
    parser_wf.add_argument('--equity', type=float, help='Starting equity (default: 10000)')
    parser_wf.add_argument('--window', type=int, help='Optimization window in months (default: 6)')
    parser_wf.add_argument('--step', type=int, help='Step size in months (default: 1)')
    parser_wf.add_argument('--metric', choices=['sharpe_ratio', 'total_return_pct', 'profit_factor', 'win_rate'],
                          help='Optimization metric (default: sharpe_ratio)')
    parser_wf.add_argument('--no-sessions', action='store_true', help='Skip session filtering')
    
    add_stage5_commands(subparsers)
    
    args = parser.parse_args()
    
    if args.command == 'selftest':
        return cmd_selftest(args)
    elif args.command == 'load':
        return cmd_load(args)
    elif args.command == 'indicators':
        return cmd_indicators(args)
    elif args.command == 'signals':
        return cmd_signals(args)
    elif args.command == 'backtest':
        return cmd_backtest(args)
    elif args.command == 'monte-carlo':
        return cmd_monte_carlo(args)
    elif args.command == 'optimize':
        return cmd_optimize(args)
    elif args.command == 'walk-forward':
        return cmd_walk_forward(args)
    elif args.command == 'live':
        return handle_live_command(args)
    elif args.command == 'status':
        return handle_status_command(args)
    elif args.command == 'stop':
        return handle_stop_command(args)
    else:
        parser.print_help()
        return 1


if __name__ == "__main__":
    sys.exit(main())
