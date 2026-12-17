"use client";
import Image from "next/image";
import {useEffect,useRef,useState} from "react";
import styles from "./page-reader.module.css";
export function PageReader({src,alt}:{src:string;alt:string}){
 const [zoom,setZoom]=useState(100),[full,setFull]=useState(false),[failed,setFailed]=useState(false);
 const dialog=useRef<HTMLDialogElement>(null);
 useEffect(()=>{if(full)dialog.current?.showModal();},[full]);
 const controls=<div className={styles.controls}><button type="button" className="button secondary" disabled={zoom<=100} onClick={()=>setZoom(n=>Math.max(100,n-25))} aria-label="Pomniejsz stronę">−</button><output aria-live="polite">{zoom}%</output><button type="button" className="button secondary" disabled={zoom>=250} onClick={()=>setZoom(n=>Math.min(250,n+25))} aria-label="Powiększ stronę">+</button><button type="button" className="button secondary" onClick={()=>setZoom(100)}>Dopasuj szerokość</button>{!full&&<button type="button" className="button primary" onClick={()=>setFull(true)}>Czytaj w dużym podglądzie</button>}</div>;
 const sheet=<div className={styles.viewport} tabIndex={0} role="region" aria-label="Oryginalna strona — przewijaj po powiększeniu">{failed?<p role="alert">Nie udało się odczytać strony. Odśwież podgląd.</p>:<div className={styles.paper} style={{width:`${zoom}%`}}><Image unoptimized width={1240} height={1754} src={src} alt={alt} onError={()=>setFailed(true)}/></div>}</div>;
 return <div className={styles.reader}>{!full&&<>{controls}<p className={styles.tip}>Powiększ drobny druk. Po powiększeniu możesz przesuwać stronę palcem lub przewijać ją klawiaturą.</p>{sheet}</>}{full&&<dialog ref={dialog} className={styles.dialog} aria-label="Duży podgląd oryginalnej strony" onClose={()=>setFull(false)}><div className={styles.top}><strong>{alt}</strong><button type="button" className="button secondary" autoFocus onClick={()=>dialog.current?.close()}>Zamknij duży podgląd</button></div>{controls}{sheet}</dialog>}</div>;
}
