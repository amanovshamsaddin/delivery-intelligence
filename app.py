from pathlib import Path
import json
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from map_render import METRICS,map_points,map_lines,grid_map,flow_map,map_layout,stepped_scale

ROOT=Path(__file__).resolve().parent/'data'
st.set_page_config(page_title='Delivery Intelligence',page_icon='🚗',layout='wide')
TEAL='#167C74';NAVY='#17324A';GOLD='#D99B46';GREY='#A0ADB7';BLUE='#698CA9'
px.defaults.template='plotly_white';px.defaults.color_discrete_sequence=[TEAL,GOLD,BLUE,GREY,NAVY]
st.markdown('''<style>.block-container{max-width:1600px;padding-top:2rem;padding-bottom:3rem}[data-testid="stMetric"]{border:1px solid #DDE5E6;padding:14px;border-radius:10px;background:white}[data-testid="stMetricValue"]{font-size:1.75rem;color:#17324A}h1,h2,h3{letter-spacing:-.03em}</style>''',unsafe_allow_html=True)
def read(name):return pd.read_csv(ROOT/(name+'.csv'))
def money(x):return f'${x:,.2f}' if np.isfinite(x) else '—'
def num(x,d=0):return f'{x:,.{d}f}'
def ratio(a,b):return a/b if b else np.nan
def metrics(items):
    for c,(n,v) in zip(st.columns(len(items)),items):c.metric(n,v)
def chart(fig,height=360,legend=True):
    fig.update_layout(height=height,margin=dict(l=65,r=28,t=65 if legend else 25,b=55),font=dict(color=NAVY),legend_title_text='',legend=dict(orientation='h',yanchor='bottom',y=1.03,x=0),hoverlabel=dict(bgcolor='white'))
    fig.update_xaxes(automargin=True);fig.update_yaxes(automargin=True)
    st.plotly_chart(fig,width='stretch',theme=None,config={'displaylogo':False})
def table(g):st.dataframe(g,width='stretch',hide_index=True)
def rates(g,cost):
    g=g.copy();g['contribution']=g.earnings-g.km*cost;return g
def display(g,keys):
    cols=keys+['activities','earnings','earnings_km','earnings_hour','avg_minutes','avg_km','contribution']
    return g[cols].round(2).rename(columns={**{'street_label':'Street','suburb':'Suburb','merchant':'Merchant','daypart':'Daypart','activities':'Activities','earnings':'Earnings ($)','earnings_km':'$/km','earnings_hour':'$/active h','avg_minutes':'Avg min','avg_km':'Avg km','contribution':'Est. contribution ($)'}})

if not (ROOT/'metadata.json').exists():st.error('No prepared public dataset. Run the local export script first.');st.stop()
meta=json.loads((ROOT/'metadata.json').read_text());daily=read('daily');daily['date']=pd.to_datetime(daily.date)
with st.sidebar:
    st.title('Delivery Intelligence');st.caption('MELBOURNE · PERSONAL ANALYTICS')
    page=st.radio('Explore',['Overview','Time & earnings','Melbourne map','Have I Served You?','Merchants','Promotions','Cost & projections','Data quality'])
    lo,hi=daily.date.min().date(),daily.date.max().date();dates=st.date_input('Financial date range',(lo,hi),min_value=lo,max_value=hi,help='Applies to Overview and financial projections. Geographic, merchant, time and audit summaries use the entire published period.')
    if len(dates)!=2:st.info('Select both dates.');st.stop()
    st.divider();st.subheader('Cost assumptions')
    fuel_price=st.number_input('Petrol ($/L)',0.,5.,1.85,.05);fuel_l=st.number_input('Fuel consumption (L/100 km)',0.,30.,10.24,.1);wear=st.number_input('Other vehicle allowance ($/km)',0.,2.,.10,.01);cost=fuel_price*fuel_l/100+wear
    st.caption(f'Estimated variable cost: {money(cost)}/km. Before tax.')
    st.caption('Public aggregate edition · no individual trip records or customer addresses.')
d=daily[daily.date.between(pd.Timestamp(dates[0]),pd.Timestamp(dates[1]))];gross=d.gross.sum();online=d.online.sum();active=d.active.sum();bonus=d.promo.sum();detail=d.detail_earnings.sum();distance=d.km.sum()
st.title('Delivery Intelligence');st.caption(f'Melbourne delivery activity · {lo:%d %b %Y} – {hi:%d %b %Y} · AUD')
if page=='Overview':
    st.caption(f'Financial selection: {dates[0]:%d %b %Y} – {dates[1]:%d %b %Y}')
    metrics([('Gross earnings',money(gross)),('Recorded trips',num(d.trips.sum())),('Online hours',num(online,1)),('Gross / online hour',money(ratio(gross,online)))])
    metrics([('Detailed activities',num(d.activities.sum())),('Detailed distance',num(distance,1)+' km'),('Active utilisation',f'{ratio(active,online):.1%}' if online else '—'),('Promo / gross',f'{ratio(bonus,gross):.1%}' if gross else '—')])
    st.subheader('Earnings over time');freq=st.segmented_control('Group by',['Day','Week','Month'],default='Week') or 'Week'
    if len(d):
        f=d.set_index('date')[['gross','promo']].resample({'Day':'D','Week':'W-SUN','Month':'MS'}[freq]).sum().reset_index();f['Other earnings']=f.gross-f.promo;f['Promotions']=f.promo;f['Cumulative gross']=f.gross.cumsum()
        chart(px.bar(f,x='date',y=['Other earnings','Promotions'],labels={'date':'Period','value':'AUD'}),390);chart(px.line(f,x='date',y='Cumulative gross',labels={'date':'Period','Cumulative gross':'Cumulative gross ($)'}),300,False)
    a,b=st.columns(2)
    with a:
        st.subheader('Where the money came from');q=pd.DataFrame({'Component':['Base earnings','Support & tips','Promotions'],'AUD':[d.base.sum(),d.support.sum(),bonus]})
        if q.AUD.ge(0).all() and q.AUD.sum()>0:
            fig=px.pie(q,names='Component',values='AUD',hole=.66,color_discrete_sequence=[TEAL,BLUE,GOLD]);fig.update_traces(textposition='inside',textinfo='percent',hovertemplate='%{label}<br>$%{value:,.2f}<extra></extra>');fig.update_layout(height=330,margin=dict(l=20,r=20,t=10,b=75),legend=dict(orientation='h',y=-.12,x=.5,xanchor='center'),font=dict(color=NAVY));st.plotly_chart(fig,width='stretch',theme=None,config={'displaylogo':False})
        else:table(q)
    with b:
        st.subheader('Time on the road');fig=go.Figure(go.Bar(x=[active,max(online-active,0)],y=['Active','Other online'],orientation='h',marker_color=[TEAL,GREY],text=[f'{active:.1f} h',f'{max(online-active,0):.1f} h'],textposition='auto',cliponaxis=False));fig.update_layout(height=330,margin=dict(l=115,r=35,t=15,b=65),font=dict(color=NAVY));fig.update_xaxes(title='Hours',range=[0,max(active,online-active,1)*1.12],automargin=True);fig.update_yaxes(automargin=True);st.plotly_chart(fig,width='stretch',theme=None,config={'displaylogo':False})
    st.subheader('Detailed delivery economics');metrics([('Delivery earnings',money(detail)),('Detailed $/km',money(ratio(detail,distance))),('Detailed $/active h',money(ratio(detail*60,d.minutes.sum()))),('Est. detailed contribution',money(detail-distance*cost))]);st.caption('Daily totals and detailed activities have different coverage. Detailed contribution excludes waiting, unrecorded kilometres and fixed expenses. Promotions are not added twice.')
elif page=='Melbourne map':
    st.subheader('Melbourne · Delivery atlas');st.caption('All published dates · zoom and pan freely. Street points represent public road midpoints, not customer locations.')
    stg=read('streets');base=read('suburbs');geo=read('suburb_points');mode='Street points' if len(stg) else 'Suburb bubbles'
    with st.expander('Map settings · more views and colours',expanded=False):
        mode=st.selectbox('Map view',['Street points','Street lines','Street heatmap','Area grid','Suburb bubbles','Suburb flows'],index=0 if len(stg) else 4);metric=st.selectbox('Colour metric',list(METRICS),format_func=METRICS.get);style=st.selectbox('Basemap',['carto-darkmatter','carto-positron','open-street-map','white-bg']);levels=st.toggle('10 discrete colour bands',True);minimum=st.number_input('Minimum activities',1,1000,1);radius=st.slider('Heat radius',10,80,30,5);cell=st.select_slider('Grid size (metres)',options=[500,1000,2000],value=1000);subs=st.multiselect('Suburbs (street and suburb views)',sorted(base.suburb.unique()))
    metrics([('Total activities',num(meta['activities'])),('Named streets in source',num(meta['streets'])),('Destination suburbs',num(meta['suburbs'])),('Local street matching',f"{meta['matched']/max(meta['activities'],1):.1%}")])
    def filt(g):
        g=rates(g,cost);g=g[g.activities.ge(minimum)&g[metric].notna()];return g[g.suburb.isin(subs)] if subs and 'suburb' in g else g
    fig=None
    if mode in ('Street points','Street lines'):
        g=filt(stg);g['label']=g.street_label+' · '+g.suburb
        if len(g):
            if mode=='Street points':fig=map_points(g,metric,style,levels)
            else:
                roads=json.loads((ROOT/'roads.json').read_text());lookup={}
                for r in roads:lookup.setdefault((r['key'],r['street_key']),[]).append(r)
                fig=map_lines(g,lookup,metric,style)
        st.caption(f'{len(g):,} named street groups shown · {int(g.activities.sum()):,} activities. All matched streets can appear in the frequency view. Other street metrics require at least three activities.')
    elif mode=='Street heatmap':
        # Smooth coarse aggregated cells, not customer-linked street points.
        g=read('grid_500');g=g[g.activities.ge(minimum)]
        if len(g):fig=px.density_map(g,lat='lat',lon='lon',z='activities',radius=radius,color_continuous_scale=stepped_scale() if levels else 'Teal');map_layout(fig,g.lat,g.lon,style)
        st.caption('Smoothed 500 m cell counts; cells with fewer than three activities are omitted. Density always uses frequency. Suburb filters do not apply.')
    elif mode=='Area grid':
        g=filt(read('grid_'+str(cell)))
        if len(g):fig=grid_map(g,metric,cell,style,levels)
        st.caption('Aggregated road reference points; cells with fewer than three activities are omitted. Cell boundaries are approximate. Suburb filters do not apply.')
    elif mode=='Suburb bubbles':
        g=filt(geo);g['label']=g.suburb
        if len(g):fig=map_points(g,metric,style,levels)
    else:
        g=read('flows');g=g[g.transitions.ge(minimum)].nlargest(30,'transitions')
        if len(g):fig=flow_map(g,style)
        st.caption('Consecutive recorded destination suburbs within 60 minutes; straight lines are not actual driving routes. Suburb and colour filters do not apply.')
    if fig is not None:st.plotly_chart(fig,width='stretch',theme=None,config={'displaylogo':False,'scrollZoom':True})
    else:st.info('No published groups match these settings. Try another view or lower the minimum to one.')
    with st.expander('Street and suburb rankings'):
        st.subheader('Most served streets');table(display(rates(stg,cost).sort_values('activities',ascending=False),['street_label','suburb']));st.subheader('Suburbs');table(display(rates(base,cost).sort_values('activities',ascending=False),['suburb']))
    st.caption('Vicmap Transport, State of Victoria (CC BY 4.0) · GeoNames (CC BY 3.0). [Data sources and methodology](https://discover.data.vic.gov.au/dataset/vicmap-transport) · [Locality data](https://www.geonames.org/export/zip/).')
elif page=='Time & earnings':
    st.subheader('Working patterns');st.caption('All published dates · weekday/hour groups below three activities are suppressed.')
    g=read('time');days=['Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday'];metric=st.selectbox('Calendar heatmap',['activities','earnings','avg_earnings','earnings_hour'],format_func=METRICS.get);v=g.pivot(index='weekday',columns='hour',values=metric).reindex(index=days,columns=range(24));fig=go.Figure(go.Heatmap(z=v.values,x=[f'{i:02d}:00' for i in range(24)],y=days,colorscale='Teal',hovertemplate='%{y} %{x}<br>%{z:,.2f}<extra></extra>'));fig.update_yaxes(autorange='reversed');chart(fig,430,False)
    st.subheader('Daypart efficiency');table(display(rates(read('daypart'),cost).sort_values('activities',ascending=False),['daypart']));st.subheader('Daily financial summary · selected dates');table(d.round(2).sort_values('date',ascending=False))
elif page=='Have I Served You?':
    import re

    st.header('🚗 Have I Served You?')
    st.write("Have I ever delivered to your street in Melbourne? Let's find out!")

    streets = read('streets')

    def normalise_street(value):
        value = re.sub(r'[^a-z0-9 ]', '', str(value).lower())
        words = value.split()
        aliases = {
            'st': 'street',
            'rd': 'road',
            'ave': 'avenue',
            'ct': 'court',
            'dr': 'drive',
            'cres': 'crescent',
            'pl': 'place',
            'blvd': 'boulevard',
            'ln': 'lane',
            'cl': 'close',
            'pde': 'parade',
            'tce': 'terrace',
            'hwy': 'highway',
            'gr': 'grove'
        }
        if words:
            words[-1] = aliases.get(words[-1], words[-1])
        return ' '.join(words)
    query = st.text_input(
        'What is your street name?',
        placeholder='Start typing a street name...',
        help='Enter the first few letters and press Enter.'
    )

    search = normalise_street(query)

    if len(search) >= 2:
        matches = streets[
            streets.street_label.map(normalise_street)
            .str.startswith(search, na=False)
        ].copy()

        if not matches.empty:
            matches['label'] = (
                matches.street_label + ', ' + matches.suburb
            )

            options = sorted(matches.label.unique())

            st.caption(f'{len(options)} matching streets found')

            selected = st.selectbox(
                'Did you mean one of these streets?',
                options,
                index=None,
                placeholder='Confirm your street...',
                key=f'street_search_{search}'
            )

            if selected:
                result = matches[
                    matches.label == selected
                ].copy()

                visits = int(result.activities.sum())

                st.success(
                    "Yes! I've delivered to this street! 🎉"
                )

                st.metric('Recorded delivery activities', visits)

                fig = map_points(
                    result, 'activities',
                    'carto-darkmatter', True
                )

                fig.update_layout(
                    map_zoom=15,
                    height=500,
                    coloraxis_showscale=False
                )

                st.plotly_chart(
                    fig,
                    width='stretch',
                    theme=None,
                    config={
                        'displaylogo': False,
                        'scrollZoom': True
                    }
                )

        else:
            st.info(
                "Nope! No matching street in my mapped "
                "delivery history yet. Maybe one day! 😄"
            )

    elif query:
        st.caption('Enter at least two letters.')

    st.caption(
        'Street-level delivery history only. '
        'Street points represent road midpoints, '
        'not customer addresses. '
        'A match does not confirm delivery to your household.'
    )
elif page=='Merchants':
    st.subheader('Merchant intelligence');st.caption('All published dates · branch names normalised conservatively; groups below three activities omitted.')
    g=rates(read('merchants'),cost);search=st.text_input('Search merchant');minimum=st.slider('Minimum activity count',3,30,3);metric=st.selectbox('Rank by',['activities','earnings','earnings_hour','earnings_km','avg_minutes'],format_func=METRICS.get);g=g[g.activities.ge(minimum)&g.merchant.str.contains(search,case=False,regex=False,na=False)].sort_values(metric,ascending=False)
    if len(g):chart(px.bar(g.head(15).sort_values(metric),x=metric,y='merchant',orientation='h',labels={metric:METRICS[metric],'merchant':''}),520,False);table(display(g,['merchant']))
    else:st.info('No matching merchants.')
elif page=='Promotions':
    st.subheader('Incentive economics');p=read('promotions');st.caption('All published dates · monthly totals, no individual event records. Do not add these to daily gross again.')
    metrics([('Recorded paid',money(p.paid.sum())),('Recorded missed',money(p.missed.sum())),('Recorded offered',money(p.offered.sum())),('Paid / offered',f'{ratio(p.paid.sum(),p.offered.sum()):.1%}')]);q=p.groupby('month',as_index=False)[['paid','missed']].sum();chart(px.bar(q,x='month',y=['paid','missed'],barmode='group',labels={'value':'AUD','month':'Month'}));table(p)
    st.subheader('Gross without incentives · selected dates');metrics([('Recorded gross',money(gross)),('Daily bonus / promo',money(bonus)),('Gross excluding daily promo',money(gross-bonus)),('Hourly gross without promo',money(ratio(gross-bonus,online)))])
elif page=='Cost & projections':
    st.subheader('Delivery economics calculator');st.caption('Adjust the assumptions. No savings target. Projections are scenarios, not guaranteed forecasts; before tax.')
    a,b,c=st.columns(3);hours=a.number_input('Online hours / week',0.,100.,20.,1.);rate=b.number_input('Gross earnings / online hour ($)',0.,150.,float(np.clip(ratio(gross,online) if online else 25,0,150)),.5);kmh=c.number_input('Total driving km / online hour',0.,100.,20.,1.);fixed=st.number_input('Fixed weekly business costs ($)',0.,2000.,0.,5.);km=hours*kmh;rev=hours*rate;petrol=km*fuel_l*fuel_price/100;other=km*wear;net=rev-petrol-other-fixed
    metrics([('Weekly gross',money(rev)),('Weekly distance',num(km)+' km'),('Petrol estimate',money(petrol)),('Est. weekly contribution',money(net))]);metrics([('Other variable costs',money(other)),('Contribution / hour',money(ratio(net,hours))),('Break-even gross / hour',money(ratio(petrol+other+fixed,hours))),('Monthly contribution',money(net*52/12))]);h=st.slider('Projection horizon (weeks)',4,104,26);q=pd.DataFrame({'Week':range(h+1)});q['Base case']=q.Week*net;q['Lower gross (−15%)']=q.Week*(rev*.85-petrol-other-fixed);q['Higher gross (+15%)']=q.Week*(rev*1.15-petrol-other-fixed);chart(px.line(q,x='Week',y=list(q.columns[1:]),labels={'value':'Cumulative contribution ($)'}),420)
    st.subheader('Extra quest calculator');a,b,c,e=st.columns(4);quest=a.number_input('Extra quest reward ($)',0.,1000.,20.,1.);eh=b.number_input('Extra online hours',0.,24.,1.,.25);ek=c.number_input('Extra driving (km)',0.,500.,20.,1.);base=e.number_input('Additional delivery earnings ($)',0.,2000.,25.,1.);v=base+quest-ek*cost;metrics([('If quest earned',money(v)),('If quest missed',money(base-ek*cost)),('Contribution / extra hour',money(ratio(v,eh)))])
else:
    st.subheader('Data quality');st.caption('Full snapshot audit · no individual records shown.')
    metrics([('Activities',num(meta['activities'])),('Toll records reconciled',num(meta['toll_records'])),('Reimbursements explained',money(meta['toll_total'])),('Unresolved review records',num(meta['remaining_review']))]);table(pd.DataFrame({'Check':['Daily component difference ($)','Detail component difference ($)','Remaining review difference ($)','Duplicate source IDs','Nonpositive distance','Nonpositive duration'],'Value':[meta[k] for k in ['daily_component_gap','detail_component_gap','remaining_review_gap','duplicate_ids','nonpositive_distance','nonpositive_duration']]}));st.caption('Reconciliation recognises source reimbursement amounts when the earnings differences and component sums balance. Source workbook not modified.')
st.divider();st.caption('Delivery Intelligence · DataVery · Historical single-worker case study. Not a forecast of delivery demand across Melbourne.')
