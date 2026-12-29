"use strict";
// Node-side inspection only. Index a 1024^3 lattice in sparse 16^3 pages.
// Never allocate a full bounding box, and charge typed arrays separately from
// V8's managed heap. Occupied cells always have a nonzero material or part ID.
const mask=1008*(1048576+1024+1);
const offset=i=>(i&15)|((i>>>6)&240)|((i>>>12)&3840);
const restore=i=>(i&15)|((i&240)<<6)|((i&3840)<<12);
let allocated=0;
const ceiling=128*1024*1024;
class Cells{
  constructor(Type=Uint32Array){
    this.Type=Type;
    this.pages=new Map();
    this.size=0;
  }
  get(i){
    const block=this.pages.get(i&mask);
    return block?block[offset(i)]||undefined:undefined;
  }
  set(i,value){
    const key=i&mask;
    let block=this.pages.get(key);
    if(!block){
      const size=this.Type.BYTES_PER_ELEMENT*4096;
      if(allocated+size>ceiling)throw Error("Inspection page limit reached");
      allocated+=size;
      block=new this.Type(4096);
      this.pages.set(key,block);
    }
    const o=offset(i);
    if(!block[o])this.size++;
    block[o]=value;
  }
  delete(i){
    const block=this.pages.get(i&mask);
    if(!block)return false;
    const o=offset(i);
    if(!block[o])return false;
    block[o]=0;
    this.size--;
    return true;
  }
  *keys(){
    for(const [key,block] of this.pages){
      for(let o=0;o<4096;o++)if(block[o])yield key|restore(o);
    }
  }
  *[Symbol.iterator](){
    for(const [key,block] of this.pages){
      for(let o=0;o<4096;o++)if(block[o])yield [key|restore(o),block[o]];
    }
  }
  clear(){
    for(const block of this.pages.values())block.fill(0);
    this.size=0;
  }
  release(){
    allocated-=this.pages.size*4096*this.Type.BYTES_PER_ELEMENT;
    this.pages.clear();this.size=0;
  }
}
class Owners extends Cells{
  constructor(names){
    super(Uint8Array);
    this.names=[undefined,...names];
    this.ids=new Map(names.map((s,i)=>[s,i+1]));
  }
  get(i){return this.names[super.get(i)]}
  set(i,value){super.set(i,this.ids.get(value))}
  *[Symbol.iterator](){
    for(const [key,code] of super[Symbol.iterator]())yield [key,this.names[code]];
  }
}
module.exports={Cells,Owners};
