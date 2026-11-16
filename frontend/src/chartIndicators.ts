import {
  HistogramSeries, LineSeries, LineStyle, type IChartApi, type ISeriesApi, type UTCTimestamp,
} from 'lightweight-charts'
import type { MarketCandle, MarketInterval } from './api'
import { bollingerBands, macd, movingAverage, relativeStrength, type IndicatorSetting } from './indicators'

const lineDefaults = { crosshairMarkerVisible: false, priceLineVisible: false, lineWidth: 2 } as const

export class ChartIndicators {
  private averages: Partial<Record<'sma' | 'ema', ISeriesApi<'Line'>>> = {}
  private bands?: { middle: ISeriesApi<'Line'>; upper: ISeriesApi<'Line'>; lower: ISeriesApi<'Line'> }
  private volume?: ISeriesApi<'Histogram'>
  private rsi?: ISeriesApi<'Line'>
  private convergence?: { line: ISeriesApi<'Line'>; signal: ISeriesApi<'Line'>; histogram: ISeriesApi<'Histogram'> }

  constructor(private readonly chart: IChartApi) {}

  private addPane() {
    const factor = this.chart.panes()[0]?.getStretchFactor() ?? 1
    const pane = this.chart.addPane()
    pane.setStretchFactor(factor * 0.24)
    return pane
  }

  sync(candles: readonly MarketCandle[], interval: MarketInterval, settings: readonly IndicatorSetting[],
       times: readonly UTCTimestamp[], precision: number) {
    const priceFormat = { type: 'price', precision, minMove: 10 ** -precision } as const
    const lineData = (values: Map<number, number>) => times.map((time) => {
      const value = values.get(time * 1000)
      return value === undefined ? { time } : { time, value }
    })

    for (const kind of ['sma', 'ema'] as const) {
      const setting = settings.find((row) => row.kind === kind && row.visible)
      if (!setting || (setting.kind !== 'sma' && setting.kind !== 'ema')) {
        const line = this.averages[kind]
        if (line) this.chart.removeSeries(line)
        delete this.averages[kind]
        continue
      }

      const line = this.averages[kind] ??= this.chart.addSeries(LineSeries, {
        ...lineDefaults, color: kind === 'sma' ? '#326bcc' : '#ad6a18',
      })
      line.applyOptions({ title: kind.toUpperCase() + ' ' + setting.period, priceFormat })
      line.setData(lineData(movingAverage(candles, interval, setting)))
    }

    const bollinger = settings.find((row) => row.kind === 'bollinger' && row.visible)
    if (bollinger?.kind === 'bollinger') {
      const bandOptions = { ...lineDefaults, color: '#8e49b8', lineWidth: 1, lastValueVisible: false } as const
      this.bands ??= {
        middle: this.chart.addSeries(LineSeries, { ...bandOptions, lineStyle: LineStyle.Dashed, title: 'BB' }),
        upper: this.chart.addSeries(LineSeries, bandOptions),
        lower: this.chart.addSeries(LineSeries, bandOptions),
      }
      const values = bollingerBands(candles, interval, bollinger.period, bollinger.deviation)
      for (const key of ['middle', 'upper', 'lower'] as const) {
        this.bands[key].applyOptions({ priceFormat })
        this.bands[key].setData(lineData(values[key]))
      }
    } else if (this.bands) {
      for (const line of Object.values(this.bands)) this.chart.removeSeries(line)
      this.bands = undefined
    }

    if (settings.some((row) => row.kind === 'volume' && row.visible)) {
      this.volume ??= this.addPane().addSeries(HistogramSeries, {
        priceFormat: { type: 'volume' }, priceLineVisible: false,
      })
      const bars = new Map(candles.map((row) => [row.open_ms, row]))
      this.volume.setData(times.map((time) => {
        const row = bars.get(time * 1000)
        if (!row) return { time }
        const value = Number(row.volume)
        if (!Number.isFinite(value) || value < 0) return { time }
        return { time, value, color: Number(row.close) >= Number(row.open) ? '#27946eaa' : '#c95b65aa' }
      }))
    } else if (this.volume) {
      this.chart.removeSeries(this.volume)
      this.volume = undefined
    }

    const rsi = settings.find((row) => row.kind === 'rsi' && row.visible)
    if (rsi?.kind === 'rsi') {
      if (!this.rsi) {
        this.rsi = this.addPane().addSeries(LineSeries, {
          ...lineDefaults, color: '#8e49b8', title: 'RSI',
          autoscaleInfoProvider: () => ({ priceRange: { minValue: 0, maxValue: 100 } }),
        })
        for (const price of [30, 70]) this.rsi.createPriceLine({
          price, color: '#778293', lineWidth: 1, lineStyle: LineStyle.Dashed, axisLabelVisible: true,
        })
      }
      this.rsi.applyOptions({ title: 'RSI ' + rsi.period })
      this.rsi.setData(lineData(relativeStrength(candles, interval, rsi.period)))
    } else if (this.rsi) {
      this.chart.removeSeries(this.rsi)
      this.rsi = undefined
    }

    const macdSetting = settings.find((row) => row.kind === 'macd' && row.visible)
    if (macdSetting?.kind === 'macd') {
      if (!this.convergence) {
        const pane = this.addPane()
        this.convergence = {
          histogram: pane.addSeries(HistogramSeries, { priceLineVisible: false, lastValueVisible: false }),
          line: pane.addSeries(LineSeries, { ...lineDefaults, color: '#326bcc', title: 'MACD' }),
          signal: pane.addSeries(LineSeries, { ...lineDefaults, color: '#ad6a18' }),
        }
      }
      const values = macd(candles, interval, macdSetting)
      this.convergence.line.applyOptions({ priceFormat })
      this.convergence.signal.applyOptions({ priceFormat })
      this.convergence.histogram.applyOptions({ priceFormat })
      this.convergence.line.setData(lineData(values.line))
      this.convergence.signal.setData(lineData(values.signal))
      this.convergence.histogram.setData(lineData(values.histogram).map((point) => 'value' in point
        ? { ...point, color: point.value! >= 0 ? '#27946eaa' : '#c95b65aa' }
        : point))
    } else if (this.convergence) {
      for (const line of Object.values(this.convergence)) this.chart.removeSeries(line)
      this.convergence = undefined
    }
  }
}
