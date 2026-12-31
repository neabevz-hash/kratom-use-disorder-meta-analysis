# Additional analyses (deviations.md, D7 and D8), run after analysis.R and posthoc.R.
#
# Pre-specified in protocol §15b, §15c and §16, left out of the first analysis (D8):
#   1. exploratory moderators of L2, one at a time (k >= 10)            -> results/moderators_exploratory.csv
#   2. check of the multilevel model with rma.mv, cluster-robust        -> results/multilevel_rma_mv.csv
#   3. influence diagnostics of the inverse-variance model              -> results/influence.csv
#   4. logit prevalence against its standard error                      -> figures/funnel_L2.{pdf,png}
# Post hoc, labelled as such in the paper:
#   5. type of instrument added to the registered multilevel model      -> results/multilevel_instrument.csv
#   6. robustness of the levels in North America and of single samples  -> results/sensitivity_levels.csv
#      (Hartung-Knapp, regular users left out, companion report of S06, S07 and S13 recoded,
#      Singh et al. 2019 from its abstract: D7)
#   7. dosing frequency in S11: one to three doses, and departure from a linear trend -> results/posthoc_frequency_shape.csv
#   8. figure of the three levels in the North American samples         -> figures/levels_NA.{pdf,png}
# Run from the repository root: Rscript papers/kratom-use-disorder-prevalence/analysis/additional.R

suppressPackageStartupMessages({ library(metafor); library(lme4); library(clubSandwich); library(dplyr); library(readr); library(ggplot2) })
args <- commandArgs(trailingOnly = TRUE)
paper <- if (length(args) >= 1) args[1] else "papers/kratom-use-disorder-prevalence"
res <- file.path(paper, "analysis", "results"); figs <- file.path(paper, "analysis", "figures")
s <- read_csv(file.path(paper, "forms", "samples.csv"), show_col_types = FALSE, na = c("", "NR", "NA"))
prim <- read_csv(file.path(paper, "analysis", "data", "primary.csv"), show_col_types = FALSE) %>%
  mutate(regular = ifelse(tolower(regular_use_required) %in% c("no", "nr", "na", ""), "no", "yes"),
         scale = ifelse(code == "L2-scale", "yes", "no"),
         non_dsm = ifelse(code %in% c("L2-scale", "L2-screen"), "yes", "no")) %>%
  left_join(select(s, sample_id, age_mean, male = pct_male, dy = data_years, funding = industry_funding), by = "sample_id")
L2 <- filter(prim, level == "L2") %>%
  mutate(data_year = suppressWarnings(as.numeric(substr(dy, 1, 4))), age_mean = suppressWarnings(as.numeric(age_mean)),
         male = suppressWarnings(as.numeric(male)), opioid = suppressWarnings(as.numeric(pct_other_opioid_use)),
         community = ifelse(sample_type == "community_users", "yes", "no"),
         period_current = ifelse(use_period %in% c("current", "past 30 days"), "yes", "no"),
         traditional = ifelse(product_form == "traditional leaf", "yes", "no"),
         advocacy = ifelse(recruitment_channel == "advocacy or vendor channels", "yes", "no"),
         grey = ifelse(pub_status == "journal", "no", "yes"))
r2 <- function(x) round(x, 2)
pct <- function(x) round(100 * x, 1)

# ---------------------------------------------------------------- 1. exploratory moderators, one at a time
mods <- list(
  c("scale", "Dependence scale vs DSM-5 criteria (ASSIST sample left out)"), c("community", "Community vs other samples"),
  c("period_current", "Current or past-30-day use vs longer reference period"), c("traditional", "Traditional leaf vs other products"),
  c("advocacy", "Recruitment through advocacy or vendor channels vs other"), c("data_year", "Year of data collection (per year)"),
  c("age_mean", "Mean age (per year)"), c("male", "Percentage male (per 10 points)"), c("jbi_2", "JBI item 2, yes vs no"),
  c("jbi_6", "JBI item 6, yes vs no"), c("jbi_9", "JBI item 9, yes vs no or unclear"), c("grey", "Grey literature vs journal article"),
  c("opioid", "Share with non-prescribed opioid use"), c("funding", "Kratom-industry funding"))
one <- function(v, label) {
  d <- L2[!is.na(L2[[v]]), ]
  if (v == "scale") d <- filter(d, code != "L2-screen")
  if (v == "male") d$male <- d$male / 10
  if (v %in% c("jbi_2", "jbi_6", "jbi_9")) d[[v]] <- ifelse(d[[v]] == "yes", "yes", "no")
  empty <- function(why) tibble(moderator = label, k = nrow(d), OR = NA, lo = NA, hi = NA, p = NA, note = why)
  if (nrow(d) < 10) return(empty("k < 10: not analyzed"))
  if (length(unique(d[[v]])) < 2) return(empty("no variation between samples"))
  if (!is.numeric(d[[v]]) && min(table(d[[v]])) < 2) return(empty("a category with one sample"))
  conv <- TRUE
  m <- withCallingHandlers(tryCatch(rma.glmm(xi = cases, ni = n, mods = as.formula(paste("~", v)), data = d, measure = "PLO", method = "ML"),
                                    error = function(e) NULL),
                           warning = function(w) { if (grepl("converge", conditionMessage(w))) conv <<- FALSE; invokeRestart("muffleWarning") })
  if (!is.null(m) && conv)
    return(tibble(moderator = label, k = m$k, OR = r2(exp(m$beta[2])), lo = r2(exp(m$ci.lb[2])), hi = r2(exp(m$ci.ub[2])), p = signif(m$pval[2], 2), note = ""))
  f <- glmer(as.formula(paste("cbind(cases, n - cases) ~", v, "+ (1 | sample_id)")), data = d, family = binomial, control = glmerControl(optimizer = "bobyqa"))
  cf <- summary(f)$coefficients[2, ]
  tibble(moderator = label, k = nrow(d), OR = r2(exp(cf[1])), lo = r2(exp(cf[1] - 1.96 * cf[2])), hi = r2(exp(cf[1] + 1.96 * cf[2])),
         p = signif(cf[4], 2), note = "lme4 glmer (bobyqa)")
}
expl <- bind_rows(lapply(mods, function(m) one(m[1], m[2])))
write_csv(expl, file.path(res, "moderators_exploratory.csv"))

# ---------------------------------------------------------------- 2. rma.mv check; 5. instrument added to the model
mm <- prim %>% mutate(level3 = factor(level, levels = c("L1", "L2", "L3")),
                      region3 = factor(region, levels = c("North America", "Southeast Asia", "Europe")),
                      regular = factor(regular, levels = c("no", "yes")))
es <- escalc(measure = "PLO", xi = cases, ni = n, data = mm)
mv <- rma.mv(yi, vi, mods = ~ level3 + region3 + regular, random = ~ 1 | sample_id / level, data = es, method = "REML")
ct <- coef_test(mv, vcov = "CR2", cluster = es$sample_id)
ci <- conf_int(mv, vcov = "CR2", cluster = es$sample_id)
write_csv(tibble(term = rownames(mv$beta), OR = r2(exp(ci$beta)), lo = r2(exp(ci$CI_L)), hi = r2(exp(ci$CI_U)), p = signif(ct$p_Satt, 2)),
          file.path(res, "multilevel_rma_mv.csv"))

fit <- function(form, d, label) {
  f <- glmer(form, data = d, family = binomial, control = glmerControl(optimizer = "bobyqa"))
  cf <- summary(f)$coefficients
  tibble(model = label, term = rownames(cf), OR = r2(exp(cf[, 1])), lo = r2(exp(cf[, 1] - 1.96 * cf[, 2])), hi = r2(exp(cf[, 1] + 1.96 * cf[, 2])),
         p = signif(cf[, 4], 2), n_samples = length(unique(d$sample_id)))
}
f0 <- cbind(cases, n - cases) ~ level3 + region3 + regular + (1 | sample_id)
inst <- bind_rows(fit(f0, mm, "registered model"), fit(update(f0, . ~ . + scale), mm, "+ dependence scale (KDS, SDS, LDQ)"),
                  fit(update(f0, . ~ . + non_dsm), mm, "+ any instrument not based on DSM criteria (scales and ASSIST)"),
                  fit(f0, filter(mm, non_dsm == "no"), "estimates based on DSM criteria only"))
write_csv(inst, file.path(res, "multilevel_instrument.csv"))

# ---------------------------------------------------------------- 3. influence, 4. funnel plot (IV model of sensitivity 9)
e2 <- escalc(measure = "PLO", xi = cases, ni = n, data = L2, slab = paste(first_author, year))
iv <- rma(yi, vi, data = e2, method = "REML", test = "knha")
inf <- influence(iv)
write_csv(tibble(sample_id = L2$sample_id, sample = paste(L2$first_author, L2$year), rstudent = r2(inf$inf$rstudent), cook_d = r2(inf$inf$cook.d),
                 weight = round(weights(iv), 1), influential = inf$is.infl), file.path(res, "influence.csv"))
for (ext in c("pdf", "png")) {
  out <- file.path(figs, paste0("funnel_L2.", ext))
  if (ext == "pdf") pdf(out, width = 5.5, height = 4.2) else png(out, width = 5.5, height = 4.2, units = "in", res = 300)
  par(mar = c(4.2, 4.2, 0.6, 0.6)); funnel(iv, xlab = "Logit prevalence of moderate-to-severe disorder or dependence", ylab = "Standard error"); dev.off()
}

# ---------------------------------------------------------------- 6. robustness of the levels
glmm <- function(d, label) {
  m <- suppressWarnings(rma.glmm(xi = cases, ni = n, data = d, measure = "PLO", method = "ML")); p <- predict(m, transf = transf.ilogit)
  tibble(analysis = label, k = m$k, n = sum(d$n), prev = pct(p$pred), lo = pct(p$ci.lb), hi = pct(p$ci.ub), pi_lo = pct(p$pi.lb), pi_hi = pct(p$pi.ub))
}
hk <- function(d, label) {
  m <- rma(yi, vi, data = escalc(measure = "PLO", xi = cases, ni = n, data = d), method = "REML", test = "knha"); p <- predict(m, transf = transf.ilogit)
  tibble(analysis = label, k = m$k, n = sum(d$n), prev = pct(p$pred), lo = pct(p$ci.lb), hi = pct(p$ci.ub), pi_lo = pct(p$pi.lb), pi_hi = pct(p$pi.ub))
}
na <- function(l) filter(prim, level == l, region == "North America")
set <- function(d, id, x, m) { d$cases[d$sample_id == id] <- x; d$n[d$sample_id == id] <- m; d }
L1 <- filter(prim, level == "L1")
singh <- function(x) bind_rows(L1, tibble(sample_id = "R3180", level = "L1", cases = x, n = 150, region = "Southeast Asia"))
lev <- bind_rows(
  hk(na("L1"), "L1, North America, inverse variance with Hartung-Knapp"), hk(na("L2"), "L2, North America, inverse variance with Hartung-Knapp"),
  hk(na("L3"), "L3, North America, inverse variance with Hartung-Knapp"),
  glmm(filter(na("L1"), regular == "no"), "L1, North America, without the sample restricted to regular users"),
  glmm(filter(na("L2"), regular == "no"), "L2, North America, without the sample restricted to regular users"),
  glmm(filter(na("L3"), regular == "no"), "L3, North America, without the sample restricted to regular users"),
  glmm(filter(na("L2"), !sample_id %in% c("S10", "S11")), "L2, North America, without the two largest samples"),
  glmm(set(na("L1"), "S06", 238, 357), "L1, North America, S06 from its companion report (238/357)"),
  glmm(singh(148), "L1, all samples, with Singh et al. (2019) from its abstract (148/150)"),
  glmm(singh(149), "L1, all samples, with Singh et al. (2019) from its abstract (149/150)"),
  glmm(set(L2, "S07", 4, 10), "L2, S07 as classified by its author (4/10)"),
  glmm(set(L2, "S13", 0, 9), "L2, S13 restricted to past-3-month users (0/9)"))
write_csv(lev, file.path(res, "sensitivity_levels.csv"))

# ---------------------------------------------------------------- 7. shape of the frequency gradient in S11
fr <- read_csv(file.path(res, "posthoc_frequency_groups.csv"), show_col_types = FALSE)
lin <- glm(cbind(cases, n - cases) ~ doses, data = fr, family = binomial); sat <- glm(cbind(cases, n - cases) ~ factor(doses), data = fr, family = binomial)
low <- glm(cbind(cases, n - cases) ~ doses, data = filter(fr, doses <= 3), family = binomial)
g <- function(d) pct(sum(d$cases) / sum(d$n))
write_csv(tibble(pct_1_3 = g(filter(fr, doses <= 3)), pct_4 = g(filter(fr, doses == 4)), pct_5_6 = g(filter(fr, doses >= 5)),
                 OR_per_dose_1_3 = r2(exp(coef(low)[2])), p_1_3 = signif(summary(low)$coefficients[2, 4], 2),
                 p_departure_from_linear = signif(anova(lin, sat, test = "Chisq")[2, 5], 2)), file.path(res, "posthoc_frequency_shape.csv"))

# ---------------------------------------------------------------- 8. severity levels in the five North American samples
pl <- read_csv(file.path(res, "pooled.csv"), show_col_types = FALSE)
lv <- c(L1 = "Any\n(2 or more criteria)", L2 = "Moderate to severe\n(4 or more criteria)", L3 = "Severe\n(6 or more criteria)")
d <- filter(prim, region == "North America") %>% rowwise() %>%
  mutate(p = 100 * cases / n, lo = 100 * binom.test(cases, n)$conf.int[1], hi = 100 * binom.test(cases, n)$conf.int[2]) %>% ungroup() %>%
  mutate(lab = sprintf("%s %s, n = %s%s", first_author, year, format(n, big.mark = ",", trim = TRUE), ifelse(regular == "yes", " (regular users)", "")), pooled = "no")
q <- bind_rows(lapply(names(lv), function(l) { r <- filter(pl, analysis == paste0(l, ", North America")); tibble(level = l, p = r$prev, lo = r$lo, hi = r$hi, lab = "Pooled", pooled = "yes") }))
ord <- filter(d, level == "L1") %>% arrange(p) %>% pull(lab)
d <- bind_rows(select(d, level, p, lo, hi, lab, pooled), q) %>%
  mutate(lab = factor(lab, levels = c("Pooled", rev(ord))), panel = factor(lv[level], levels = lv), txt = sprintf("%.1f", p))
g8 <- ggplot(d, aes(x = p, y = lab)) + geom_errorbarh(aes(xmin = lo, xmax = hi), height = 0.2) +
  geom_point(aes(shape = pooled), size = 2.6, fill = "black") + geom_text(aes(x = hi, label = txt), hjust = -0.35, size = 2.9) +
  facet_wrap(~ panel, nrow = 1) + scale_shape_manual(values = c(no = 16, yes = 23), guide = "none") +
  scale_x_continuous(limits = c(0, 60), breaks = seq(0, 60, 20)) + labs(x = "Kratom use disorder, % (95% CI)", y = NULL) +
  theme_minimal(base_size = 10) + theme(panel.spacing.x = unit(1, "lines"))
ggsave(file.path(figs, "levels_NA.pdf"), g8, width = 7.5, height = 3.1); ggsave(file.path(figs, "levels_NA.png"), g8, width = 7.5, height = 3.1, dpi = 300, bg = "white")

print(expl, n = 20, width = 200); print(read_csv(file.path(res, "multilevel_rma_mv.csv"), show_col_types = FALSE)); print(inst, n = 40)
print(read_csv(file.path(res, "influence.csv"), show_col_types = FALSE)); print(lev, width = 200); print(read_csv(file.path(res, "posthoc_frequency_shape.csv"), show_col_types = FALSE))
