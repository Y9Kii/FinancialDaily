import { Component, ReactNode } from "react"

export class ErrorBoundary extends Component<{children:ReactNode},{hasError:boolean}> {
  state={hasError:false}
  static getDerivedStateFromError(){return{hasError:true}}
  render(){return this.state.hasError ? <div className="card" style={{textAlign:"center",padding:"3rem",cursor:"pointer"}} onClick={()=>{this.setState({hasError:false});location.reload()}}><div style={{fontSize:"1rem",fontWeight:600,color:"var(--red)",marginBottom:"0.5rem"}}>Page Error</div><div style={{fontSize:"0.8125rem",color:"var(--text-secondary)"}}>Click to refresh</div></div> : this.props.children}
}
