import pyarrow.fs as fs, pyarrow.dataset as ds, pyarrow.compute as pc, pyarrow.parquet as pq, sys, time
s3=fs.S3FileSystem(anonymous=True,region='us-west-2',proxy_options=__import__('os').environ['HTTPS_PROXY'],tls_ca_file_path='/root/.ccr/ca-bundle.crt')
W,S,E,N=128.05,35.93,128.65,36.50
t=sys.argv[1]; th={'water':'base','land_use':'base','land':'base','place':'places','division_area':'divisions','land_cover':'base','infrastructure':'base'}[t]
d=ds.dataset(f'overturemaps-us-west-2/release/2026-12-16.0/theme={th}/type={t}',filesystem=s3,format='parquet')
f=(pc.field('bbox','xmin')<E)&(pc.field('bbox','xmax')>W)&(pc.field('bbox','ymin')<N)&(pc.field('bbox','ymax')>S)
cols=[c for c in ['id','names','class','subtype','categories','basic_category','geometry','bbox','elevation','country','addresses'] if c in d.schema.names]
t0=time.time();tb=d.to_table(filter=f,columns=cols);print(t,tb.num_rows,round(time.time()-t0),'s',cols)
pq.write_table(tb,f'/tmp/ov/{t}.parquet')
