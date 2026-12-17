'use strict';

// Both inputs use the same 100 ms analysis windows. Live time comes from the
// device and is independent of packet boundaries, browser refresh and IMU rate.
function motionSamples(fixture) {
  const emg = Array.from({length:16},()=>[]);
  const data = {emg, times:[], gyro:[], gyroTimes:[], phases:[], phaseRows:[], windows:[], envelope:[]};
  const rms = xs => Math.sqrt(xs.reduce((s,x)=>s+x*x,0)/xs.length);
  function centered(values,start) {
    let mean=0, sum=0;
    for(let i=start;i<values.length;i++) {
      const delta=values[i]-mean;
      mean+=delta/(i-start+1);
      sum+=delta*(values[i]-mean);
    }
    return Math.sqrt(sum/(values.length-start));
  }
  let phaseStart, gyroStart;
  function reset() {
    for(const row of [...emg,data.times,data.gyro,data.gyroTimes,data.windows,data.envelope]) row.length=0;
    data.phases=Array.from({length:4},()=>({samples:{emg:0,imu:0}}));
    data.phaseRows=Array(4).fill(null);
    data.limit=data.gyroMax=1;
    data.emgHz=data.imuHz=data.duration=0;
  }
  function append(frame) {
    const i=frame.index;
    if(i===0) reset();
    if(i!==data.windows.length || !frame.emg.length || !frame.imu.length) throw Error('stream');
    const start=data.times.length;
    if(i%25===0) { phaseStart=start; gyroStart=data.gyro.length; }
    for(const [us,row] of frame.emg) {
      data.times.push(i*100+us/1000);
      for(let k=0;k<16;k++) emg[k].push(row[k]);
    }
    for(const [us,value] of frame.imu) {
      data.gyroTimes.push(i*100+us/1000);
      data.gyro.push(value);
      data.gyroMax=Math.max(data.gyroMax,value);
    }
    const levels=emg.map(row=>centered(row,start));
    data.windows.push(levels);
    data.envelope.push(rms(levels));
    data.limit=Math.max(data.limit,Math.ceil(Math.max(...levels)));
    const phase=Math.floor(i/25);
    const profile=emg.map(row=>centered(row,phaseStart));
    data.phaseRows[phase]=profile;
    data.phases[phase]={
      emg_rms:rms(profile),gyro_rms:rms(data.gyro.slice(gyroStart)),
      samples:{emg:data.times.length-phaseStart,imu:data.gyro.length-gyroStart}
    };
    data.duration=(i+1)*100;
    data.emgHz=frame.emgHz;
    data.imuHz=frame.imuHz;
  }
  function synthetic() {
    const {emgHz,imuHz}=fixture;
    const channels=fixture.emg.map(s=>Int16Array.from(atob(s),c=>c.charCodeAt(0)-128));
    for(let i=0;i<100;i++) {
      append({index:i,emgHz,imuHz,
        emg:Array.from({length:emgHz/10},(_,j)=>[j*1e6/emgHz,channels.map(row=>row[i*emgHz/10+j])]),
        imu:Array.from({length:imuHz/10},(_,j)=>[j*1e6/imuHz,fixture.gyro[i*imuHz/10+j]])});
    }
  }
  synthetic();
  return Object.assign(data,{append,synthetic,reset});
}
