function s(e,t){const n=[];let a=0;for(const r of e){if(r.verified&&r.level>=t){n.push(r.station);a+=r.level;}}n.sort();return{stations:n,mean:n.length?a/n.length:0};}window.summarizeReadings=s;
