\getenv winpath WINPATH
\getenv url URL
\getenv quoted QUOTED
\getenv apos APOS
\getenv spaced SPACED
select probe.log(concat_ws('|', :'winpath', :'url', :'quoted', :'apos', :'spaced'));
