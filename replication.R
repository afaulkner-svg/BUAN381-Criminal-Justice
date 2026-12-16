# Independent R replication of the default page results (base R only).
# Run from the repository root:  Rscript scripts/replication.R
# Mirrors scripts/replication.py. Run by the student on macOS: all page values reproduced.
SEED <- 10; SHARE <- .70; K <- 5; KNOTS <- 3; KNN_K <- 15
RCOLS <- c("SENTTOT","XFOLSOR","XCRHISSR","AGE")
CCOLS <- c("Recidivism_Within_3years","Prior_Arrest_Episodes_Felony","Prior_Arrest_Episodes_Misd","Prior_Conviction_Episodes_Felony","Age_Group","Education_Score","Prison_Years_Score")
RN <- c("Degree 1","Degree 2","Degree 3","Degree 4","Spline","Multivariate linear","KNN regression"); CN <- c("M1 LPM","M2 Logit","M3 Probit","M4 KNN")
lamgrid <- function(lo, hi) c(0, 10^(lo + (hi - lo) * (0:29) / 29))
RG <- lamgrid(-3, 4); CG <- lamgrid(-4, 1)
RK <- c(1,3,5,7,9,11,15,21,25,31,41,51,75,101,151); CK <- c(1,3,5,9,15,21,31,41,51,75,101,151,201)
sd1 <- function(x) sd(x); out <- list(); put <- function(k, v) out[[k]] <<- v
shuffled <- function(n, seed) { a <- 0:(n - 1); s <- seed
  for (i in (n - 1):1) { s <- (1664525 * s + 1013904223) %% 2^32; j <- floor(s / 4294967296 * (i + 1)); t <- a[i + 1]; a[i + 1] <- a[j + 1]; a[j + 1] <- t }
  a }
folds <- function(A, k) lapply(0:(k - 1), function(f) { i <- (seq_len(nrow(A)) - 1) %% k; list(fit = A[i != f, , drop = FALSE], val = A[i == f, , drop = FALSE]) })
q7 <- function(x, p) quantile(x, p, type = 7, names = FALSE)
basis <- function(A, spec) {
  x <- A[, 2]; m <- mean(x); s <- sd(x); kn <- NULL
  if (spec[[1]] == "poly") f <- function(B) sapply(1:spec[[2]], function(j) ((B[, 2] - m) / s)^j)
  else if (spec[[1]] == "spline") {
    lo <- min(x); hi <- max(x); q <- q7(x, (1:spec[[2]]) / (spec[[2]] + 1)); kn <- sort(unique(q[q > lo & q < hi]))
    xi <- (c(lo, kn, hi) - m) / s; Kn <- length(xi); d3 <- function(z, j) (pmax(0, z - xi[j])^3 - pmax(0, z - xi[Kn])^3) / (xi[Kn] - xi[j])
    f <- function(B) { z <- (B[, 2] - m) / s; cbind(z, sapply(1:(Kn - 2), function(j) d3(z, j) - d3(z, Kn - 1))) }
  } else f <- function(B) B[, -1, drop = FALSE]
  F <- as.matrix(f(A)); cm <- colMeans(F); cs <- apply(F, 2, sd)
  list(f = function(B) sweep(sweep(as.matrix(f(B)), 2, cm), 2, cs, "/"), knots = kn)
}
lin_solve <- function(X, y, lam, pen) { n <- nrow(X); p <- ncol(X); G <- crossprod(X) / n; cc <- as.vector(crossprod(X, y - mean(y))) / n
  if (pen == "ridge") return(list(b0 = mean(y), b = solve(G + lam * diag(p), cc)))
  b <- rep(0, p)
  for (it in 1:200000) { ch <- 0
    for (j in 1:p) { r <- cc[j] - sum(G[j, ] * b) + G[j, j] * b[j]; v <- sign(r) * max(abs(r) - lam / 2, 0) / G[j, j]; ch <- max(ch, abs(v - b[j])); b[j] <- v }
    if (ch < 1e-12 * max(1e-12, max(abs(cc)))) break }
  list(b0 = mean(y), b = b) }
glm_solve <- function(X, y, link, lam, pen) { n <- nrow(X); p <- ncol(X); Z <- cbind(1, X); t <- rep(0, p + 1)
  cdf <- if (link == "logit") plogis else pnorm; pdf <- if (link == "logit") function(z) plogis(z) * (1 - plogis(z)) else dnorm
  cost <- function(t) { pr <- pmin(pmax(cdf(Z %*% t), 1e-12), 1 - 1e-12); -mean(y * log(pr) + (1 - y) * log(1 - pr)) + lam * (if (pen == "lasso") sum(abs(t[-1])) else sum(t[-1]^2)) }
  cur <- cost(t)
  for (it in 1:100) { z <- as.vector(Z %*% t); pr <- pmin(pmax(cdf(z), 1e-12), 1 - 1e-12); d <- pdf(z); v <- pr * (1 - pr)
    g <- -as.vector(crossprod(Z, (y - pr) * d / v)) / n; H <- crossprod(Z * (d * d / v), Z) / n
    if (pen == "ridge" || lam == 0) { P <- diag(c(0, rep(2 * lam, p))); step <- solve(H + P, -(g + P %*% t)); step <- as.vector(step) }
    else { step <- rep(0, p + 1)
      for (s in 1:10000) { ch <- 0
        for (j in 1:(p + 1)) { grad <- g[j] + sum(H[j, ] * step); c0 <- t[j] + step[j]; zz <- H[j, j] * c0 - grad
          nv <- (if (j > 1) sign(zz) * max(abs(zz) - lam, 0) else zz) / H[j, j]; ch <- max(ch, abs(nv - c0)); step[j] <- nv - t[j] }
        if (ch < 1e-12) break } }
    a <- 1; repeat { nt <- t + a * step; nc <- cost(nt); if (nc <= cur + 1e-13 || a < 1e-4) break; a <- a / 2 }
    ch <- max(abs(nt - t)); t <- nt; cur <- nc; if (ch < 1e-9) break }
  list(b0 = t[1], b = t[-1]) }
fitm <- function(A, spec, lam = 0, pen = "ridge") { bs <- basis(A, spec); X <- bs$f(A); y <- A[, 1]; m <- list(spec = spec, f = bs$f, knots = bs$knots, X = X, y = y)
  if (spec[[1]] == "knn") return(m)
  s <- if (spec[[1]] %in% c("logit", "probit")) glm_solve(X, y, spec[[1]], lam, pen) else lin_solve(X, y, lam, pen); m$b0 <- s$b0; m$b <- s$b
  m$link <- switch(spec[[1]], logit = plogis, probit = pnorm, function(z) z); m }
predm <- function(m, B, k = NULL) { if (m$spec[[1]] != "knn") return(m$link(m$b0 + as.vector(m$f(B) %*% m$b)))
  k <- if (is.null(k)) m$spec[[2]] else k; Q <- m$f(B)
  sapply(1:nrow(Q), function(i) { d <- rowSums((m$X - matrix(Q[i, ], nrow(m$X), ncol(m$X), byrow = TRUE))^2); lim <- sort(d)[min(k, length(d))] + 1e-9; mean(m$y[d <= lim]) }) }
auc <- function(y, p) { r <- rank(p); n1 <- sum(y); n0 <- length(y) - n1; (sum(r[y == 1]) - n1 * (n1 + 1) / 2) / (n1 * n0) }
conf <- function(y, p, t = .5) { yes <- p >= t; c(tn = sum(y == 0 & !yes), fp = sum(y == 0 & yes), fn = sum(y == 1 & !yes), tp = sum(y == 1 & yes)) }
score <- function(y, p, cls) if (!cls) list(rmse = sqrt(mean((y - p)^2))) else { c <- conf(y, p); list(acc = unname((c["tp"] + c["tn"]) / length(y)), auc = auc(y, p)) }
cvof <- function(parts, cls) if (!cls) list(rmse = sqrt(mean(sapply(parts, function(f) mean((f$y - f$p)^2))))) else list(acc = mean(sapply(parts, function(f) score(f$y, f$p, TRUE)$acc)), auc = mean(sapply(parts, function(f) auc(f$y, f$p))))
r10 <- function(v) round(v, 10)
tune <- function(train, test, spec, grid, cls, kind, pen = "ridge") { fs <- folds(train, K); sets <- c(list(list(fit = train, val = NULL)), fs); preds <- list(); models <- NULL
  for (si in seq_along(sets)) { st <- sets[[si]]; tg <- if (is.null(st$val)) list(train, test) else list(st$val)
    if (kind == "k") { m <- fitm(st$fit, list("knn", 1)); preds[[si]] <- lapply(tg, function(T) lapply(grid, function(k) predm(m, T, k))) }
    else { ms <- lapply(grid, function(v) if (kind == "lam") fitm(st$fit, spec, v, pen) else fitm(st$fit, list("spline", v)))
      preds[[si]] <- lapply(tg, function(T) lapply(ms, function(m) predm(m, T))); if (is.null(st$val)) models <- ms } }
  lapply(seq_along(grid), function(i) list(value = grid[i], model = if (kind == "k") NULL else models[[i]],
    cv = cvof(lapply(seq_along(fs), function(f) list(y = fs[[f]]$val[, 1], p = preds[[f + 1]][[1]][[i]])), cls),
    test = score(test[, 1], preds[[1]][[2]][[i]], cls))) }
best <- function(curve, cls) { b <- 1
  for (i in seq_along(curve)[-1]) { a <- curve[[i]]$cv; c <- curve[[b]]$cv
    if (if (cls) (r10(a$acc) > r10(c$acc) || (r10(a$acc) == r10(c$acc) && r10(a$auc) > r10(c$auc))) else r10(a$rmse) < r10(c$rmse)) b <- i }
  b }
near_tie <- function(cvs, ord, tol, higher) { b <- if (higher) max(cvs[ord]) else min(cvs[ord])
  for (i in ord) if (if (higher) cvs[i] >= b - tol - 1e-12 else cvs[i] <= b * (1 + tol) + 1e-12) return(i) }
run <- function(cls) {
  A <- as.matrix(read.csv(if (cls) "data/cleaned/recidivism_clean.csv" else "data/cleaned/sentencing_clean.csv")[, if (cls) CCOLS else RCOLS]); mode(A) <- "numeric"
  tag <- if (cls) "cls" else "reg"; names <- if (cls) CN else RN; cols <- if (cls) CCOLS else RCOLS
  for (j in seq_along(cols)) { a <- A[, j]; c <- cols[j]; put(paste0(tag, "|desc|", c, "|mean"), mean(a)); put(paste0(tag, "|desc|", c, "|median"), median(a)); put(paste0(tag, "|desc|", c, "|sd"), sd(a))
    put(paste0(tag, "|desc|", c, "|min"), min(a)); put(paste0(tag, "|desc|", c, "|max"), max(a)); put(paste0(tag, "|corr_with_output|", c), cor(A[, 1], a)) }
  ids <- shuffled(nrow(A), SEED); n <- floor(nrow(A) * SHARE + .5); tri <- ids[1:n] + 1; tei <- ids[(n + 1):nrow(A)] + 1; train <- A[tri, ]; test <- A[tei, ]
  pix <- read.csv("data/partition_indices.csv", stringsAsFactors = FALSE)
  ex <- pix$row_in_cleaned_csv[pix$task == (if (cls) "classification" else "regression") & pix$set == "train"]
  cat(tag, "training rows identical to the page's exported indices:", identical(as.integer(ex), as.integer(tri)), "\n")
  put(paste0(tag, "|partition|n_train"), n); put(paste0(tag, "|partition|sum_train_ids"), sum(tri))
  specs <- if (cls) list(list("lpm"), list("logit"), list("probit"), list("knn", KNN_K)) else c(lapply(1:4, function(d) list("poly", d)), list(list("spline", KNOTS), list("linear"), list("knn", KNN_K)))
  cvs <- list(); models <- list(); tests <- list()
  for (i in seq_along(specs)) { sp <- specs[[i]]; nm <- names[i]; m <- fitm(train, sp); models[[i]] <- m; pt <- predm(m, train); ph <- predm(m, test); tests[[i]] <- ph
    cv <- cvof(lapply(folds(train, K), function(f) list(y = f$val[, 1], p = predm(fitm(f$fit, sp), f$val))), cls); cvs[[i]] <- cv
    for (s in c("train", "cv", "test")) { r <- switch(s, train = score(train[, 1], pt, cls), cv = cv, test = score(test[, 1], ph, cls)); for (k in names(r)) put(paste0(tag, "|bench|", nm, "|", s, "|", k), r[[k]]) }
    if (sp[[1]] != "knn") { put(paste0(tag, "|coef|", nm, "|b0"), m$b0); for (j in seq_along(m$b)) put(paste0(tag, "|coef|", nm, "|b", j), m$b[j]) }
    if (!is.null(m$knots)) for (j in seq_along(m$knots)) put(paste0(tag, "|knot|", nm, "|", j), m$knots[j])
    if (cls) { cf <- conf(test[, 1], ph); for (k in names(cf)) put(paste0("cls|confusion|", nm, "|", k), cf[[k]]) } }
  if (cls) { sel <- near_tie(sapply(cvs, function(c) c$acc), 1:4, 0, TRUE); p <- predm(models[[1]], train); q <- tests[[1]]
    put("cls|lpm|train_below0", sum(p < 0)); put("cls|lpm|train_above1", sum(p > 1)); put("cls|lpm|test_below0", sum(q < 0)); put("cls|lpm|test_above1", sum(q > 1)) }
  else { c <- sapply(cvs, function(x) x$rmse); deg <- near_tie(c, 1:4, 0, FALSE); par <- sapply(seq_along(specs), function(i) if (specs[[i]][[1]] == "knn") 1000 else length(models[[i]]$b) + 1)
    cand <- c(deg, 5, 6, 7); sel <- near_tie(c, cand[order(par[cand])], 0, FALSE) }
  put(paste0(tag, "|selected|index"), sel)
  for (i in seq_along(specs)) { sp <- specs[[i]]; nm <- names[i]
    runs <- if (sp[[1]] == "knn") list(setting = tune(train, test, sp, if (cls) CK else RK, cls, "k"))
      else if (sp[[1]] == "spline") list(setting = tune(train, test, sp, 1:5, cls, "knots"))
      else list(ridge = tune(train, test, sp, if (cls) CG else RG, cls, "lam", "ridge"), lasso = tune(train, test, sp, if (cls) CG else RG, cls, "lam", "lasso"))
    for (pen in names(runs)) { cur <- runs[[pen]]; c <- cur[[best(cur, cls)]]; put(paste0(tag, "|tune|", nm, "|", pen, "|value"), c$value)
      for (k in names(c$cv)) put(paste0(tag, "|tune|", nm, "|", pen, "|cv_", k), c$cv[[k]]); for (k in names(c$test)) put(paste0(tag, "|tune|", nm, "|", pen, "|test_", k), c$test[[k]])
      if (!is.null(c$model)) { put(paste0(tag, "|tunecoef|", nm, "|", pen, "|b0"), c$model$b0); for (j in seq_along(c$model$b)) put(paste0(tag, "|tunecoef|", nm, "|", pen, "|b", j), c$model$b[j]) } } } }
run(FALSE); run(TRUE)
ref <- read.csv("data/page_values.csv", stringsAsFactors = FALSE); bad <- 0
for (i in seq_len(nrow(ref))) { k <- ref$key[i]; v <- out[[k]]; if (is.null(v) || abs(v - ref$value[i]) > 1e-5 * max(1, abs(ref$value[i]))) { bad <- bad + 1; if (bad <= 30) cat("DIFF", k, ref$value[i], if (is.null(v)) NA else v, "\n") } }
cat(nrow(ref), "page values,", nrow(ref) - bad, "reproduced,", bad, "differ\n")
