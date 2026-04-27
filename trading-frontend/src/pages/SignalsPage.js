import React, { useEffect, useState } from 'react';
import Layout from '../components/Layout';
import Pagination, { PAGE_SIZE } from '../components/Pagination';
import { getSignals } from '../api/client';

const ACTION_COLOR = { BUY: 'var(--green)', SELL: 'var(--red)', HOLD: 'var(--yellow)' };

const Badge = ({ text, color }) => (
  <span style={{
    padding: '2px 8px', borderRadius: 4, fontSize: 11,
    fontFamily: 'var(--mono)', fontWeight: 700,
    background: color + '22', color, border: `1px solid ${color}44`,
  }}>
    {text}
  </span>
);

const Bar = ({ value }) => (
  <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
    <div style={{
      width: 80, height: 4, background: 'var(--border)', borderRadius: 2, overflow: 'hidden',
    }}>
      <div style={{
        width: `${value * 100}%`, height: '100%', borderRadius: 2,
        background: value >= 0.8 ? 'var(--green)' : value >= 0.6 ? 'var(--yellow)' : 'var(--red)',
      }} />
    </div>
    <span style={{ fontFamily: 'var(--mono)', fontSize: 11, color: 'var(--text2)' }}>
      {(value * 100).toFixed(0)}%
    </span>
  </div>
);

export default function SignalsPage() {
  const [signals, setSignals] = useState([]);
  const [loading, setLoading] = useState(true);
  const [page, setPage]       = useState(1);

  useEffect(() => {
    getSignals(200).then(r => { setSignals(r.data); setLoading(false); }).catch(() => setLoading(false));
    const t = setInterval(() => getSignals(200).then(r => setSignals(r.data)).catch(() => {}), 10000);
    return () => clearInterval(t);
  }, []);

  const paged = signals.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE);

  return (
    <Layout title="AI 신호">
      <div style={{
        background: 'var(--bg2)', border: '1px solid var(--border)', borderRadius: 10, overflow: 'hidden',
      }}>
        <div style={{
          padding: '14px 20px', borderBottom: '1px solid var(--border)',
          display: 'flex', alignItems: 'center', justifyContent: 'space-between',
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
            <span style={{ fontSize: 13, fontWeight: 500 }}>오픈클로 신호 목록</span>
            <span style={{ fontSize: 11, color: 'var(--text2)', fontFamily: 'var(--mono)' }}>{signals.length}건</span>
          </div>
          <span style={{ fontSize: 11, color: 'var(--text2)', fontFamily: 'var(--mono)' }}>
            10초마다 자동 갱신
          </span>
        </div>

        {loading ? (
          <div style={{ padding: 40, textAlign: 'center', color: 'var(--text2)', fontSize: 13 }}>로딩 중...</div>
        ) : signals.length === 0 ? (
          <div style={{ padding: 40, textAlign: 'center', color: 'var(--text2)', fontSize: 13 }}>신호 없음</div>
        ) : (
          <div style={{ overflowX: 'auto' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: 12 }}>
              <thead>
                <tr style={{ background: 'var(--bg3)' }}>
                  {['시간', '종목', '신호', '신뢰도', '목표가', '체결가', '괴리', '상태', '분석 내용'].map((h, i) => (
                    <th key={h} style={{
                      padding: '10px 16px',
                      textAlign: i >= 4 && i <= 6 ? 'right' : 'left',
                      color: 'var(--text2)', fontWeight: 400, fontSize: 11,
                      letterSpacing: 0.5, whiteSpace: 'nowrap',
                    }}>{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {paged.map((s, i) => (
                  <tr key={s.signal_id} style={{
                    borderTop: '1px solid var(--border)',
                    background: i % 2 === 0 ? 'transparent' : 'rgba(255,255,255,0.01)',
                  }}>
                    <td style={{ padding: '12px 16px', color: 'var(--text2)', fontFamily: 'var(--mono)', fontSize: 11, whiteSpace: 'nowrap' }}>
                      {new Date(s.created_at).toLocaleString('ko-KR', { month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit' })}
                    </td>
                    <td style={{ padding: '12px 16px', whiteSpace: 'nowrap' }}>
                      <div style={{ fontWeight: 500 }}>{s.stock_name}</div>
                      <div style={{ color: 'var(--text2)', fontFamily: 'var(--mono)', fontSize: 11 }}>{s.stock_code}</div>
                    </td>
                    <td style={{ padding: '12px 16px' }}>
                      <Badge text={s.action} color={ACTION_COLOR[s.action] || 'var(--text2)'} />
                    </td>
                    <td style={{ padding: '12px 16px' }}><Bar value={s.confidence} /></td>
                    <td style={{ padding: '12px 16px', fontFamily: 'var(--mono)', fontSize: 11, textAlign: 'right', whiteSpace: 'nowrap' }}>
                      {s.target_price ? Number(s.target_price).toLocaleString() + '원' : <span style={{ color: 'var(--text2)' }}>-</span>}
                    </td>
                    <td style={{ padding: '12px 16px', fontFamily: 'var(--mono)', fontSize: 11, textAlign: 'right', whiteSpace: 'nowrap' }}>
                      {s.executed_price ? Number(s.executed_price).toLocaleString() + '원' : <span style={{ color: 'var(--text2)' }}>-</span>}
                    </td>
                    <td style={{ padding: '12px 16px', fontFamily: 'var(--mono)', fontSize: 11, textAlign: 'right', whiteSpace: 'nowrap' }}>
                      {s.target_price && s.executed_price ? (() => {
                        const diff = ((s.executed_price - s.target_price) / s.target_price * 100);
                        const color = Math.abs(diff) < 0.5 ? 'var(--text2)' : diff > 0 ? 'var(--red)' : 'var(--green)';
                        return <span style={{ color }}>{diff >= 0 ? '+' : ''}{diff.toFixed(2)}%</span>;
                      })() : <span style={{ color: 'var(--text2)' }}>-</span>}
                    </td>
                    <td style={{ padding: '12px 16px' }}>
                      {s.rejected
                        ? <Badge text="거절" color="var(--red)" />
                        : s.executed
                          ? <Badge text="실행" color="var(--green)" />
                          : <Badge text="대기" color="var(--yellow)" />}
                    </td>
                    <td style={{ padding: '12px 16px', color: 'var(--text2)', maxWidth: 260 }}>
                      <div style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                        {s.reject_reason || s.reason}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        <Pagination total={signals.length} page={page} onChange={setPage} />
      </div>
    </Layout>
  );
}
