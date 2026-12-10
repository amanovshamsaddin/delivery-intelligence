import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

METRICS = {'activities':'Delivery frequency','earnings':'Total delivery earnings ($)',
 'avg_earnings':'Earnings per activity ($)','earnings_km':'Earnings per km ($)',
 'earnings_hour':'Earnings per active hour ($)','avg_minutes':'Mean duration (min)',
 'avg_km':'Mean distance (km)','contribution':'Estimated contribution ($)',
 'variability':'Earnings variability (SD $)','tips':'Total tips ($)'}
COLORS=['#e6f4f1','#c4e7df','#9ad8cb','#68c5b6','#3cae9e','#218c83','#176d75','#225878','#29406c','#33265c']
# Approximate local metric projection; appropriate for small Melbourne cells, not cadastral work.
LAT_M=111132.; LON_M=111320.*np.cos(np.radians(-37.8))

def filter_metric(g,metric,minimum):
    return g[(g.activities>=minimum)&np.isfinite(g[metric])].copy()

def stepped_scale(colors=COLORS):
    return [[v,c] for i,c in enumerate(colors) for v in (i/len(colors),(i+1)/len(colors))]

def limits(v):
    lo=float(v.min());hi=float(v.max())
    if lo==hi:lo=min(0.,lo) if lo>0 else lo-1.;hi=max(hi,lo+1.)
    return lo,hi

def map_layout(fig,lat,lon,style,zoom=None):
    center={'lat':float((np.min(lat)+np.max(lat))/2),'lon':float((np.min(lon)+np.max(lon))/2)}
    spread=max(float(np.ptp(lat))*1.18,float(np.ptp(lon))*.79,.008)
    z=float(np.clip(np.log2(120/spread),7,14)) if zoom is None else zoom
    fig.update_layout(map=dict(style=style,center=center,zoom=z),height=800,margin=dict(l=0,r=55,t=4,b=4),paper_bgcolor='white',font=dict(color='#17324A'),legend=dict(bgcolor='rgba(255,255,255,.92)',orientation='h',y=0,x=0),coloraxis_colorbar=dict(title=dict(text=''),thickness=15,len=.82,y=.48,x=1.015))
    return fig

def map_points(g,metric,style,levels):
    lo,hi=limits(g[metric]);fig=px.scatter_map(g,lat='lat',lon='lon',size='activities',size_max=35,color=metric,hover_name='label',hover_data={'lat':False,'lon':False,'activities':True,**({} if metric=='activities' else {'earnings':':.2f','earnings_km':':.2f','earnings_hour':':.2f'})},color_continuous_scale=stepped_scale() if levels else 'Teal',range_color=(lo,hi),labels=METRICS)
    fig.update_traces(marker=dict(opacity=.85));return map_layout(fig,g.lat,g.lon,style)

def map_lines(g,lookup,metric,style):
    lo,hi=limits(g[metric]);edges=np.linspace(lo,hi,11);fig=go.Figure()
    buckets=[([],[],[]) for _ in range(10)]
    for r in g.itertuples(index=False):
        value=getattr(r,metric);i=int(np.clip(np.searchsorted(edges,value,side='right')-1,0,9))
        lat,lon,hover=buckets[i]
        label=f'{r.street_label} · {r.suburb}<br>{r.activities} activities<br>{METRICS[metric]}: {value:,.2f}'
        for seg in lookup.get((r.key,r.street_key),[]):
            for x,y in seg['path']:lat.append(y);lon.append(x);hover.append(label)
            lat.append(None);lon.append(None);hover.append(None)
    for i,(lat,lon,hover) in enumerate(buckets):
        if lat:fig.add_trace(go.Scattermap(lat=lat,lon=lon,mode='lines',line={'color':COLORS[i],'width':2.8+i*.35},text=hover,hoverinfo='text',name=f'{edges[i]:,.1f}–{edges[i+1]:,.1f}',showlegend=True))
    # Marker layer gives stable hover targets for narrow roads.
    fig.add_trace(go.Scattermap(lat=g.lat,lon=g.lon,mode='markers',marker=dict(size=6,color=g[metric],colorscale=stepped_scale(),cmin=lo,cmax=hi,showscale=True,colorbar=dict(title=METRICS[metric])),text=[f'{r.street_label} · {r.suburb}<br>{r.activities} activities' for r in g.itertuples()],hoverinfo='text',showlegend=False))
    return map_layout(fig,g.lat,g.lon,style)

def grid_data(x,cost,cell):
    x=x.copy();x['gx']=np.floor(x.lon*LON_M/cell).astype(int);x['gy']=np.floor(x.lat*LAT_M/cell).astype(int)
    g=groups(x,['gx','gy'],cost);g['cell_id']=[f'{a}:{b}' for a,b in zip(g.gx,g.gy)];g['lat']=(g.gy+.5)*cell/LAT_M;g['lon']=(g.gx+.5)*cell/LON_M
    return g

def grid_map(g,metric,cell,style,levels):
    features=[]
    for r in g.itertuples(index=False):
        a=r.gx*cell/LON_M;b=r.gy*cell/LAT_M;c=a+cell/LON_M;d=b+cell/LAT_M
        features.append({'type':'Feature','id':r.cell_id,'properties':{},'geometry':{'type':'Polygon','coordinates':[[[a,b],[c,b],[c,d],[a,d],[a,b]]]}})
    lo,hi=limits(g[metric]);fig=go.Figure(go.Choroplethmap(geojson={'type':'FeatureCollection','features':features},locations=g.cell_id,z=g[metric],zmin=lo,zmax=hi,colorscale=stepped_scale() if levels else 'Teal',marker={'opacity':.68,'line':{'width':.6,'color':'white'}},customdata=np.column_stack([g.activities,g.earnings]),hovertemplate='%{customdata[0]:.0f} activities<br>Detailed earnings: $%{customdata[1]:.2f}<br>'+METRICS[metric]+': %{z:,.2f}<extra></extra>',colorbar={'title':METRICS[metric]}))
    return map_layout(fig,g.lat,g.lon,style)

def flow_map(g,style):
    fig=go.Figure();maxn=max(g.transitions.max(),1)
    for r in g.itertuples(index=False):
        fig.add_trace(go.Scattermap(lat=[r.origin_lat,r.destination_lat],lon=[r.origin_lon,r.destination_lon],mode='lines+markers',line={'width':1.5+7*np.sqrt(r.transitions/maxn),'color':'#197f83'},marker={'size':5,'color':'#17324A'},opacity=.66,text=[f'{r.origin} → {r.destination}<br>{r.transitions} successive arrivals']*2,hoverinfo='text',showlegend=False))
    return map_layout(fig,pd.concat([g.origin_lat,g.destination_lat]),pd.concat([g.origin_lon,g.destination_lon]),style)

